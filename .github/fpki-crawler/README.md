# Weekly FPKI crawler

The [workflow](../workflows/fpki-crawler.yml) runs in GSA/idmanagement.gov on Monday at
14:30 and 20:30 UTC and Tuesday at 02:30 and 14:30 UTC. Each run can try twice, 15 minutes
apart. Scheduled runs on forks skip all jobs. A scheduled run also skips the crawl when
GitHub Actions already has an open or merged PR from this repository's
`fpki-crawler/YYYY-Www` branch to `staging` for the current Eastern time ISO week.
The website date and a branch alone do not establish success.

To run again, open **Actions → FPKI crawler update → Run workflow** and choose
`staging`. Manual runs always attempt a fresh crawl and can update an open weekly PR.
Review the certificate changes before merging. No job merges a PR.

Each new or updated PR asks the people listed in `REVIEWERS` in the workflow for a review.
Only one of them needs to check it, and their review is optional. The PR says what to look
for and how to rerun. They need write access to be asked, and a failed request only adds a
warning to the run.

## When a run fails

- A crash, invalid report, unexplained disappearance or failed Java validation of a
  published certificate blocks the PR. Check the run summary and the `crawler-run`
  artifact for each attempt's logs and any available check results.
- For a download error, verify the affected agency's repository. For unexplained
  removals, investigate the missing certificates before rerunning.
- Setup, checksum and PR failures trigger an issue immediately. Check the pinned
  files against their trusted source or review the failed PR step and permissions.
  A PR creation error can leave a signed branch and a manual PR link in the summary.
- Other crawl failures trigger an issue on the final Tuesday slot or a failed manual
  run. GitHub can delay or drop scheduled runs. If the last slot never starts, it
  cannot raise an alert.
- With Issues enabled, the workflow maintains one bot-owned incident labeled
  `fpki-crawler`. A successful PR creation or update closes it and links the PR.
  To notify a maintainer, set the optional Actions repository variable
  `FPKI_CRAWLER_MAINTAINER` to a GitHub username or `organization/team`.
  Leave it unset for no explicit mention.

Run the offline incident tests from the repository root with
`python3 -m unittest discover -s .github/fpki-crawler`.
