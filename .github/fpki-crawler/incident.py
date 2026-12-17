"""Summarize the last attempt and maintain a single bot-owned crawler incident."""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

MARKER = '<!-- fpki-crawler-incident -->'
LABEL = 'fpki-crawler'
BOT = 'github-actions[bot]'


def clean(value):
    # Certificate fields and parser errors are external data. Keep them on one line
    # and prevent Markdown, mentions and workflow commands in the issue.
    return re.sub(r'[^\w .,()/=:+-]', ' ', str(value))[:350].strip()


def download_failure(error, baseline):
    kind = clean(error.get('kind'))
    status = error.get('status')
    reason = {
        'ConnectTimeout': 'The connection timed out',
        'ReadTimeout': 'The server took too long to send the file',
        'ConnectionError': 'The crawler could not connect to the server',
        'SSLError': 'The secure connection failed',
    }.get(kind, 'The download failed')
    if status:
        reason = f'The server returned HTTP {int(status)}'
    url = error.get('url', '')
    details = [f'{reason} ({kind}).']
    # Only link to public destinations already present in the published report.
    if re.fullmatch(r'https?://[A-Za-z0-9.-]+(?::\d+)?/[A-Za-z0-9/_.%~-]+', url):
        details.append(f'Server: `{urlsplit(url).hostname}`')
        for cert in baseline.get('valid-certs', []):
            for field in ('sia-entries', 'aia-entries'):
                entries = cert.get(field) or {}
                if url in entries:
                    name = clean(cert['subject'].split(',')[0].partition(':')[2])
                    count = len(set(entries[url] or []))
                    details.append(f'[{url}]({url}) is listed by **{name}**.')
                    if count:
                        details.append(f'The previous report listed {count} distinct certificate '
                                       'subjects at this address.')
                    return '\n\n'.join(details)
    return '\n\n'.join(details)


def describe(folder, baseline):
    if (folder / 'download-error.json').exists():
        return 'download', download_failure(json.loads((folder / 'download-error.json').read_text()),
                                            json.loads(baseline.read_text()))
    if (folder / 'summary.json').exists():
        summary = json.loads((folder / 'summary.json').read_text())
        reasons = summary.get('problems', []) + summary.get('rerun_reasons', [])
        if reasons:
            return 'validation', '\n'.join(f'- {clean(r)}' for r in reasons[:5])
    if (folder / 'crawler-exit').exists() and (folder / 'crawler-exit').read_text().strip() == '124':
        return 'crawl', 'The crawler exceeded its 30-minute time limit.'
    return 'crawl', 'The crawler or validation process stopped before producing a usable report.'


def summarize(folder, baseline):
    kind, reason = describe(folder, baseline)
    history = []
    for attempt in sorted(folder.parent.glob('attempt-*')):
        if (attempt / 'started').exists():
            started = (attempt / 'started').read_text().strip()
            _, message = describe(attempt, baseline)
            history.append(f'- {started} — {message.splitlines()[0].removeprefix("- ")}')
    if history:
        reason += '\n\n<details><summary>Attempts in this run</summary>\n\n' + '\n'.join(history) + '\n\n</details>'
    return kind, reason


def api(path, **payload):
    args = ['gh', 'api', f'repos/{os.environ["GITHUB_REPOSITORY"]}/{path}']
    method = payload.pop('method', 'POST' if payload else 'GET')
    if method != 'GET':
        args += ['--method', method, '--input', '-']
    else:
        args += ['--paginate', '--slurp']
    result = subprocess.run(args, input=json.dumps(payload), capture_output=True, text=True)
    if result.returncode:
        sys.exit(f'GitHub API request for {path} failed. {result.stderr[:300]}')
    response = json.loads(result.stdout)
    return response if method != 'GET' else [item for page in response for item in page]


def open_incident(issues):
    return next((issue for issue in issues if 'pull_request' not in issue
                 and issue['user']['login'] == BOT and (issue.get('body') or '').startswith(MARKER)), None)


def report():
    env = os.environ
    repo = f'{env["GITHUB_SERVER_URL"]}/{env["GITHUB_REPOSITORY"]}'
    run = f'{repo}/actions/runs/{env["GITHUB_RUN_ID"]}'
    workflow = f'{repo}/actions/workflows/fpki-crawler.yml'
    now = datetime.now(ZoneInfo('America/New_York'))
    monday = now.date() - timedelta(days=now.weekday())
    kind, details = json.loads(env['FAILURE']) if env.get('FAILURE') else (
        'setup', 'The workflow could not prepare or package the crawl. Check the failed step and its permissions.')
    if env.get('VERIFY') == 'failure':
        kind, details = 'integrity', 'The root certificate or Java helper failed verification. Check the pinned files and hashes before retrying.'
    if env.get('PUBLISH') == 'failure':
        kind, details = 'publish', 'The crawl passed but the PR step failed. Check the branch, workflow permissions and run summary for a manual PR link.'

    steps = {
        'download': 'Check the repository from another network. If it remains unavailable, contact the issuing agency’s PKI team.',
        'validation': 'Review the check results and missing certificates in the run artifact before accepting any removals.',
        'crawl': 'Check the last attempt in the workflow logs for the exception or timeout.',
    }
    action = steps.get(kind, 'Review the failed step in the workflow logs.')
    mention = env.get('MAINTAINER', '').strip().lstrip('@')
    owner = f'@{mention}' if re.fullmatch(r'[A-Za-z0-9-]+(?:/[A-Za-z0-9_-]+)?', mention) else ''
    title = f'FPKI crawler update needs attention — week of {monday:%b %d, %Y}'
    body = f"""{MARKER}
The weekly update did not finish. This workflow does not merge or publish changes to the website.

### What happened

{details}

### What to do

1. {action}
2. Once resolved, [run the FPKI crawler again]({workflow}) on `staging`.

[View this run and its logs]({run}) · [Run history]({workflow})

This issue closes automatically when a later run opens or updates the pull request.

{owner}"""
    return title, body


def reconcile():
    env = os.environ
    issue = open_incident(api('issues?state=open&creator=github-actions%5Bbot%5D&per_page=100'))
    if env.get('PR_URL'):
        if issue:
            api('issues/' + str(issue['number']), method='PATCH', state='closed',
                body=issue['body'] + f'\n\nRecovered. [Review the update]({env["PR_URL"]}).')
        return
    title, body = report()
    if issue:
        api('issues/' + str(issue['number']), method='PATCH', title=title, body=body)
    else:
        if not any(label['name'] == LABEL for label in api('labels?per_page=100')):
            api('labels', name=LABEL, color='005ea2', description='FPKI crawler automation')
        issue = api('issues', title=title, body=body, labels=[LABEL])
    print('Crawler issue:', issue['html_url'])


if __name__ == '__main__':
    if sys.argv[1] == 'describe':
        failure = summarize(Path(sys.argv[2]), Path(sys.argv[3]))
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            print('failure=' + json.dumps(failure), file=output)
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
            print(failure[1], file=summary)
    else:
        reconcile()
