"""Run the pinned crawler and record the accepted certificates before exclusion."""

import json
import os
from pathlib import Path

from py_crawler import __main__ as crawler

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


if __name__ == '__main__':
    # Only the final bundle writer uses this subclass. The crawler's path validation
    # and the three files it produces for the website use the upstream implementation.
    crawler.P7C = AuditedBundle
    crawler.main()
