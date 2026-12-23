"""Run the pinned crawler and record the accepted certificates before exclusion."""

import json
import os
from pathlib import Path

import requests
from py_crawler import __main__ as crawler
from py_crawler import gsa_certificate

from check_run import INVENTORY, fingerprints


class AuditedBundle(crawler.P7C):
    def get_p7b(self):
        entries = []
        for accepted in self.certs:
            sha1, sha256 = fingerprints(accepted.cert.dump())
            entries.append({
                'issuer': accepted.issuer,
                'serial-number': str(accepted.cert.serial_number),
                'sha1': sha1,
                'sha256': sha256,
            })
        output = Path(os.environ['OUTPUT_DIR'], INVENTORY)
        output.write_text(json.dumps(entries, indent=2) + '\n')
        return super().get_p7b()


class RepositoryRequests:
    """Make transient HTTP failures visible even when the crawler accepts an empty result."""

    @staticmethod
    def get(url):
        response = requests.get(url, timeout=(30, 60))
        if response.status_code == 429 or response.status_code >= 500:
            response.raise_for_status()
        return response


if __name__ == '__main__':
    # Only the final bundle writer uses this subclass. The crawler's path validation
    # and the three files it produces for the website use the upstream implementation.
    crawler.P7C = AuditedBundle
    # The pinned certificate downloader uses requests.get(url) without a timeout.
    gsa_certificate.requests = RepositoryRequests
    try:
        crawler.main()
    except requests.RequestException as error:
        failure = {'kind': type(error).__name__}
        if error.request is not None:
            failure['url'] = error.request.url
        if error.response is not None:
            failure['status'] = error.response.status_code
        Path(os.environ['OUTPUT_DIR'], 'download-error.json').write_text(json.dumps(failure))
        raise
