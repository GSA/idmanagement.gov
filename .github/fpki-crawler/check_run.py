"""Check one crawler run against the published files, and write the PR summary.

Usage: check_run.py RUN_DIR BASELINE_DIR [--exclusions FILE] [--inventory FILE] [--out DIR]
                    [--note TEXT] [--review-note TEXT]

RUN_DIR and BASELINE_DIR each hold the three crawler files. BASELINE_DIR is what the
website publishes now. Writes summary.json and pr-body.md to --out (default RUN_DIR).

A published certificate that is gone must be explained: it expired, the crawler rejected it,
or its issuer's signed revocation list lists it. Unexplained removals ask for a rerun. Only a
clean check allows a pull request. Review notes alone do not block publication.

Exit codes: 0 publish, 10 rerun, 1 fail.
"""
import argparse
import os
import hashlib
import json
import subprocess
import sys
import tempfile
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

from asn1crypto import cms, crl, pem, x509

P7B = 'CACertificatesValidatingToFederalCommonPolicyG2.p7b'
REPORT = 'crawler-lastrun.json'
GEXF = 'fpki-certs.gexf'
INVENTORY = 'accepted-certificates.json'
ROOT_SHA256 = '5f9aecc24616b2191372600dd80f6dd320c8ca5a0ceb7f09c985ebf0696934fc'
CORE = ('common_name:Federal Bridge CA', 'common_name:Federal Common Policy CA')
HELPER_FAILURES = ('Pathbuilder timed out', 'Calling pathbuilder failed')
EXPIRING_DAYS = 90
CRL_TIMEOUT = 30
CRL_MAX_BYTES = 50 * 1024 * 1024
PUBLISH, RERUN, FAIL = 0, 10, 1


class RunError(Exception):
    pass


def load_bundle(path):
    data = path.read_bytes()
    if pem.detect(data):
        _, _, data = pem.unarmor(data)
    certs = {}
    for choice in cms.ContentInfo.load(data)['content']['certificates']:
        if choice.name == 'certificate':
            der = choice.chosen.dump()
            certs[hashlib.sha256(der).hexdigest()] = (der, x509.Certificate.load(der))
    return certs


def load(folder):
    folder = Path(folder)
    for name in (P7B, REPORT, GEXF):
        if not (folder / name).is_file() or (folder / name).stat().st_size == 0:
            raise RunError(f'{name} is missing or empty')
    try:
        bundle = load_bundle(folder / P7B)
    except Exception as error:
        raise RunError(f'{P7B} could not be parsed: {error}')
    try:
        report = json.loads((folder / REPORT).read_text())
        valid, bad = report['valid-certs'], report['bad-certs']
    except Exception as error:
        raise RunError(f'{REPORT} could not be parsed: {error}')
    try:
        graph = ElementTree.parse(folder / GEXF).getroot()
    except Exception as error:
        raise RunError(f'{GEXF} could not be parsed: {error}')
    return bundle, report, valid, bad, graph


def key(record):
    return record['issuer'], str(record['serial-number'])


def certificate_key(cert):
    # Match the issuer formatting used by the pinned crawler's report.
    issuer = ','.join(f'{attribute}:{value}'
                      for attribute, values in reversed(cert.issuer.native.items())
                      for value in (reversed(values) if isinstance(values, list) else [values]))
    return issuer, str(cert.serial_number)


def fingerprints(der):
    return hashlib.sha1(der).hexdigest(), hashlib.sha256(der).hexdigest()


def accepted_fingerprints(inventory_file, bundle, old_bundle, valid):
    if inventory_file:
        try:
            entries = json.loads(Path(inventory_file).read_text())
            accepted = {key(entry): (entry['sha1'], entry['sha256']) for entry in entries}
        except (OSError, ValueError, TypeError, KeyError) as error:
            raise RunError(f'Accepted certificate inventory could not be read: {error}') from error
        if len(accepted) != len(entries):
            raise RunError('Accepted certificate inventory contains duplicate issuer and serial pairs')
        return accepted

    # Archived runs predate the inventory. Their bundles can still prove an exclusion
    # when one of them contains the exact certificate referenced by the report.
    reported = {key(record) for record in valid}
    return {identity: fingerprints(der) for der, cert in (old_bundle | bundle).values()
            if (identity := certificate_key(cert)) in reported}


def check_membership(bundle, old_bundle, valid, exclusions_file, inventory_file, problems):
    reported = {key(record): record for record in valid}
    accepted = accepted_fingerprints(inventory_file, bundle, old_bundle, valid)
    if len(reported) != len(valid) or reported.keys() != accepted.keys():
        problems.append('Accepted certificates in the report do not match the available fingerprint inventory')

    # Use the same normalization as the crawler's exclusion reader.
    try:
        exclusions = ({line.strip().replace(':', '').replace(' ', '').lower()
                       for line in Path(exclusions_file).read_text().splitlines()
                       if line.strip() and not line.startswith('#')} if exclusions_file else set())
    except OSError as error:
        raise RunError(f'Certificate exclusion list could not be read: {error}') from error

    excluded = {sha256: reported[identity] for identity, (sha1, sha256) in accepted.items()
                if identity in reported and (sha1 in exclusions or sha256 in exclusions)}
    expected = {sha256 for _, sha256 in accepted.values()} - excluded.keys()
    missing = expected - bundle.keys()
    unexpected = bundle.keys() - expected
    if missing:
        problems.append(f'{len(missing)} accepted certificates are missing from the bundle without a matching excluded thumbprint')
    if unexpected:
        problems.append(f'{len(unexpected)} certificates in the bundle are excluded or absent from the accepted inventory')
    return excluded


def short(name):
    return name.split(',')[0].split(':', 1)[-1]


def details(der, cert):
    public_key = cert.public_key
    subject = cert.subject.native
    return {
        'name': subject.get('common_name') or cert.subject.human_friendly,
        'organization': subject.get('organization_name') or '',
        'issuer_name': short_issuer(cert),
        'subject': cert.subject.human_friendly,
        'issuer': cert.issuer.human_friendly,
        'valid_from': str(cert.not_valid_before.date()),
        'valid_to': str(cert.not_valid_after.date()),
        'serial': format(cert.serial_number, 'x'),
        'sha1': hashlib.sha1(der).hexdigest(),
        'key': f'{public_key.bit_size}-bit {public_key.algorithm.upper()}',
        'signature': f'{cert.hash_algo.upper()} with {cert.signature_algo.upper()}',
    }


def download(url):
    with urllib.request.urlopen(url, timeout=CRL_TIMEOUT) as response:
        data = response.read(CRL_MAX_BYTES + 1)
    if len(data) > CRL_MAX_BYTES:
        raise ValueError('larger than the size limit')
    return data


def signed_by(crl_der, issuer):
    """True when OpenSSL confirms that the issuer's key signed the revocation list."""
    with tempfile.TemporaryDirectory() as folder:
        crl_path, issuer_path = Path(folder, 'list.crl'), Path(folder, 'issuer.pem')
        crl_path.write_bytes(crl_der)
        issuer_path.write_bytes(pem.armor('CERTIFICATE', issuer.dump()))
        result = subprocess.run(['openssl', 'crl', '-inform', 'DER', '-in', str(crl_path),
                                 '-CAfile', str(issuer_path), '-noout'],
                                capture_output=True, text=True, timeout=60)
    return result.returncode == 0 and 'verify OK' in result.stdout + result.stderr


class Revocations:
    """Looks up a published certificate on its issuer's revocation list.

    A certificate counts as revoked only when the list was downloaded from the certificate's
    own CRL distribution point, is signed by an issuer certificate in the published bundle,
    and lists the certificate's serial number.
    """

    def __init__(self, published, fetch=download):
        self.certs = [cert for _, cert in published.values()]
        self.fetch = fetch
        self.lists = {}
        self.notes = []

    def revoked_serials(self, url, target, issuers):
        if url not in self.lists:
            self.lists[url] = None
            try:
                data = self.fetch(url)
                if pem.detect(data):
                    _, _, data = pem.unarmor(data)
                certificate_list = crl.CertificateList.load(data)
                if certificate_list.issuer != target.issuer:
                    self.notes.append(f'Revocation list {url} is from a different issuer')
                    return None
                if not any(signed_by(data, issuer) for issuer in issuers):
                    self.notes.append(f'Revocation list {url} is not signed by its issuer')
                    return None
                revoked = certificate_list['tbs_cert_list']['revoked_certificates']
                self.lists[url] = {int(entry['user_certificate'].native): entry
                                   for entry in (revoked if len(revoked) else [])}
            except Exception as error:
                self.notes.append(f'Revocation list {url} could not be read: {error}')
                return None
        return self.lists[url]

    def reason(self, record):
        serial = int(record['serial-number'])
        akid = bytes.fromhex((record.get('akid') or '').replace(' ', ''))
        targets = [c for c in self.certs if c.serial_number == serial
                   and (not akid or c.authority_key_identifier == akid)]
        if len(targets) != 1:
            return None
        target = targets[0]
        issuers = [c for c in self.certs if c.subject == target.issuer
                   and (target.authority_key_identifier is None
                        or c.key_identifier == target.authority_key_identifier)]
        if not issuers:
            return None
        for point in target.crl_distribution_points:
            url = point.url
            if not url or not url.startswith(('http://', 'https://')):
                continue
            entries = self.revoked_serials(url, target, issuers)
            entry = (entries or {}).get(serial)
            if entry is None or entry.certificate_issuer_value is not None:
                continue
            why = entry.crl_reason_value
            when = entry['revocation_date'].native.date()
            return (f"revoked by the issuer on {when}"
                    + (f" ({why.native.replace('_', ' ')})" if why is not None else ''))
        return None


def short_issuer(cert):
    return cert.issuer.native.get('common_name') or cert.issuer.human_friendly


def check(run_dir, baseline_dir, exclusions_file=None, today=None, fetch=download, inventory_file=None):
    today = today or datetime.now(timezone.utc).date()
    problems, reruns, reviews, warnings = [], [], [], []
    bundle, report, valid, bad, graph = load(run_dir)
    old_bundle, _, old_valid, _, _ = load(baseline_dir)

    if ROOT_SHA256 not in bundle:
        problems.append('The Common Policy root is not in the bundle')
    namespace = {'g': graph.tag.split('}')[0].strip('{')} if graph.tag.startswith('{') else {}
    prefix = 'g:' if namespace else ''
    nodes = [n.attrib.get('id') for n in graph.iter(('{%s}' % namespace['g'] if namespace else '') + 'node')]
    edges = [(e.attrib.get('source'), e.attrib.get('target'))
             for e in graph.iter(('{%s}' % namespace['g'] if namespace else '') + 'edge')]
    if len(nodes) != len(set(nodes)) or any(a not in nodes or b not in nodes for a, b in edges):
        problems.append('The graph has duplicate nodes or edges to unknown nodes')
    if report.get('anchor') not in nodes:
        problems.append('The graph does not contain the anchor')

    helper_failures = [r for r in bad if any(text in json.dumps(r.get('pathbuilder-result', {}))
                                             for text in HELPER_FAILURES)]
    published = {certificate_key(cert): cert for _, cert in old_bundle.values()}
    published_keys = set(published)
    affected = [r for r in helper_failures if key(r) in published_keys]
    if affected:
        reruns.append(f'{len(affected)} published certificates failed or timed out in the Java helper')
    elif helper_failures:
        # Timeouts on certificates that were not published leave the bundle unchanged.
        warnings.append(f'{len(helper_failures)} validations of unpublished certificates failed or timed out '
                        'in the Java helper: ' + '; '.join(short(r['subject']) for r in helper_failures))

    excluded = check_membership(bundle, old_bundle, valid, exclusions_file, inventory_file, problems)
    current_keys, bad_by_key = {key(r) for r in valid}, {key(r): r for r in bad}
    lost = [r for r in old_valid if key(r) in published_keys - current_keys]
    vanished = []
    revocations = Revocations(old_bundle, fetch)
    for record in lost:
        if published[key(record)].not_valid_after.date() < today:
            record['_why'] = 'expired'
        elif key(record) in bad_by_key:
            result = bad_by_key[key(record)].get('pathbuilder-result') or {}
            record['_why'] = 'rejected: ' + str(result.get('details', bad_by_key[key(record)]['status']))
        else:
            # A certificate its issuer has revoked is an expected removal. Any other
            # disappearance may be a bad crawl, so it still counts toward a rerun.
            revoked = revocations.reason(record)
            if revoked:
                record['_why'] = revoked
            else:
                record['_why'] = 'not found this run'
                vanished.append(record)
    warnings += revocations.notes
    if vanished:
        subject = '1 published certificate' if len(vanished) == 1 else f'{len(vanished)} published certificates'
        reruns.append(f'{subject} disappeared without expiring, being rejected or being revoked')

    old_keys = {key(r) for r in old_valid}
    bundle_keys = {certificate_key(cert) for _, cert in bundle.values()}
    returns = [r for r in valid if key(r) not in old_keys
               and r['subject'].startswith(CORE) and not r['issuer'].startswith(CORE)
               and key(r) in bundle_keys]
    for record in returns:
        reviews.append(f'New certificate issued to {short(record["subject"])} by '
                       f'{short(record["issuer"])}. Check whether it should be excluded')

    expiring = []
    for der, cert in bundle.values():
        days = (cert.not_valid_after.date() - today).days
        if days <= EXPIRING_DAYS:
            entry = details(der, cert)
            entry['days_left'] = days
            expiring.append(entry)
    expiring.sort(key=lambda entry: (entry['valid_to'], entry['subject']))

    added = [details(*bundle[s]) for s in sorted(set(bundle) - set(old_bundle))]
    removed_reasons = {key(r): r['_why'] for r in lost}
    removed = []
    for sha in sorted(set(old_bundle) - set(bundle)):
        entry = details(*old_bundle[sha])
        entry['reason'] = ('excluded by thumbprint' if sha in excluded
                           else removed_reasons.get(certificate_key(old_bundle[sha][1]), 'left out of the bundle'))
        removed.append(entry)

    if problems:
        outcome = FAIL
    elif reruns:
        outcome = RERUN
    else:
        outcome = PUBLISH
    return {
        'outcome': {PUBLISH: 'publish', RERUN: 'rerun', FAIL: 'fail'}[outcome],
        'exit_code': outcome, 'problems': problems, 'rerun_reasons': reruns, 'review_reasons': reviews,
        'warnings': warnings,
        'counts': {'bundle': len(bundle), 'previous_bundle': len(old_bundle), 'accepted': len(valid),
                   'rejected': len(bad), 'graph_nodes': len(nodes), 'graph_edges': len(edges)},
        'added': added, 'removed': removed, 'expiring': expiring,
        'left_out_by_exclusions': [f'{short(r["subject"])} <- {short(r["issuer"])}'
                                  for sha, r in excluded.items() if sha not in bundle],
    }


def headline(summary):
    added, removed = summary['added'], summary['removed']
    if not added and not removed:
        return 'No certificate changes.'
    groups = {}
    for entry in removed:
        reason = entry['reason']
        label = ('revoked by the issuer' if reason.startswith('revoked')
                 else 'rejected by the crawler' if reason.startswith('rejected') else reason)
        groups[label] = groups.get(label, 0) + 1
    parts = [f'{len(added)} added'] if added else []
    if removed:
        parts.append(f'{len(removed)} removed (' + ', '.join(f'{n} {label}' for label, n in groups.items()) + ')')
    return '; '.join(parts) + '.'


def describe(entry):
    """One line per certificate: name, issuer, and the reason or expiry. Fingerprints, serials
    and keys are in the run's summary.json."""
    name = f"**{entry['name']}**"
    organization = entry['organization']
    if isinstance(organization, list):
        organization = ', '.join(organization)
    if organization and organization.lower() not in entry['name'].lower():
        name += f' ({organization})'
    if 'reason' in entry:
        what = entry['reason']
        if what.startswith('rejected: '):
            what = f"rejected by the crawler ({what[len('rejected: '):]})"
    else:
        what = f"valid until {entry['valid_to']}"
    return f"- {name}, issued by {entry['issuer_name']}: {what}."


def body(summary, note, review_note=''):
    lines = []
    reasons = summary['rerun_reasons'] + summary['review_reasons']
    counts = summary['counts']
    lines += [f'{headline(summary)} The bundle has {counts["bundle"]} certificates '
              f'(previously {counts["previous_bundle"]}).', '']
    if len(reasons) == 1:
        lines += [f'**Check before merging:** {reasons[0]}.', '']
    elif reasons:
        lines += ['**Check before merging:**', ''] + [f'- {reason}.' for reason in reasons] + ['']
    for title, entries in (('Added', summary['added']), ('Removed', summary['removed'])):
        if entries:
            lines += [f'**{title}**', ''] + [describe(entry) for entry in entries] + ['']
    if summary['left_out_by_exclusions']:
        lines += ['Left out by the exclusion list: ' + '; '.join(summary['left_out_by_exclusions']) + '.', '']
    if summary.get('warnings'):
        lines += ['**Warnings:**', ''] + [f'- {w}' for w in summary['warnings']] + ['']
    if review_note:
        lines += [review_note, '']
    footer = (f'{counts["accepted"]} accepted, {counts["rejected"]} rejected. Graph: {counts["graph_nodes"]} '
              f'authorities, {counts["graph_edges"]} relationships.')
    lines.append(f'<sub>{footer} {note}</sub>' if note else f'<sub>{footer}</sub>')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('run_dir')
    parser.add_argument('baseline_dir')
    parser.add_argument('--exclusions')
    parser.add_argument('--inventory', help='accepted certificate fingerprints from crawl.py')
    parser.add_argument('--out')
    parser.add_argument('--note', default='')
    parser.add_argument('--review-note', default='', help='what reviewers should check, shown above the footer')
    parser.add_argument('--warning', action='append', default=[], help='extra warning for the summary')
    parser.add_argument('--today', help='YYYY-MM-DD, for testing')
    args = parser.parse_args()
    out = Path(args.out or args.run_dir)
    out.mkdir(parents=True, exist_ok=True)
    try:
        summary = check(args.run_dir, args.baseline_dir, args.exclusions,
                        date.fromisoformat(args.today) if args.today else None,
                        inventory_file=args.inventory)
    except RunError as error:
        summary = {'outcome': 'fail', 'exit_code': FAIL, 'problems': [str(error)]}
        (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        print('fail:', error)
        if os.environ.get('GITHUB_ACTIONS'):
            print(f'::error title=Check result: fail::{error}')
        return FAIL
    summary['warnings'] += args.warning
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (out / 'pr-body.md').write_text(body(summary, args.note, args.review_note))
    print(summary['outcome'], '|', '; '.join(summary['problems'] + summary['rerun_reasons']
                                            + summary['review_reasons']) or 'no issues',
          '| added', len(summary['added']), 'removed', len(summary['removed']))
    for warning in summary['warnings']:
        print('warning:', warning)
    for entry in summary['removed']:
        print('removed:', entry['subject'], '|', entry['reason'])
    if os.environ.get('GITHUB_ACTIONS'):
        # Annotations are readable on public repositories without signing in.
        # A rerun blocks publication until a later attempt passes.
        reasons = summary['problems'] + summary['rerun_reasons'] + summary['review_reasons']
        level = 'error' if summary['outcome'] == 'fail' else 'warning' if reasons else 'notice'
        print(f"::{level} title=Check result: {summary['outcome']}::"
              f"{'; '.join(reasons) or 'no issues'}. Added {len(summary['added'])}, removed {len(summary['removed'])}.")
        for warning in summary['warnings']:
            print(f'::warning title=Check warning::{warning[:900]}')
        for entry in summary['removed'][:5]:
            print(f"::warning title=Removed certificate::{entry['subject'][:300]} | {entry['reason']}")
    return summary['exit_code']


if __name__ == '__main__':
    sys.exit(main())
