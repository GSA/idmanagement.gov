"""Commit the updated files to a branch through the GitHub API.

A commit made this way is signed by GitHub, so it shows as verified. Only publish a verified
commit. Replace an earlier run's branch only if it still points to the commit we observed.

Usage: commit_update.py BRANCH EXPECTED_SHA PARENT_SHA MESSAGE PATH [PATH ...]
Pass an empty EXPECTED_SHA for a new branch. Needs GH_TOKEN and GITHUB_REPOSITORY.
Prints the verified commit SHA.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

API = os.environ.get('GITHUB_API_URL', 'https://api.github.com')
GRAPHQL = os.environ.get('GITHUB_GRAPHQL_URL', 'https://api.github.com/graphql')
REPO = os.environ['GITHUB_REPOSITORY']
TOKEN = os.environ['GH_TOKEN']


def request_json(method, url, body=None):
    request = urllib.request.Request(
        url, method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={'Authorization': f'Bearer {TOKEN}', 'Accept': 'application/vnd.github+json',
                 'Content-Type': 'application/json',
                 'X-GitHub-Api-Version': '2022-11-28'})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f'{method} {url} failed: {error.code} {error.read().decode()[:500]}')


def call(method, path='', body=None):
    suffix = f'/{path}' if path else ''
    return request_json(method, f'{API}/repos/{REPO}{suffix}', body)


def update_branch(branch, expected, sha):
    ref = f'refs/heads/{branch}'
    if not expected:
        call('POST', 'git/refs', {'ref': ref, 'sha': sha})
        return

    # The REST update supports forced updates but cannot require a specific old SHA.
    response = request_json('POST', GRAPHQL, {
        'query': 'mutation ($input: UpdateRefsInput!) { updateRefs(input: $input) { clientMutationId } }',
        'variables': {'input': {
            'repositoryId': call('GET')['node_id'],
            'refUpdates': [{'name': ref, 'beforeOid': expected, 'afterOid': sha, 'force': True}],
        }},
    })
    if response.get('errors') or not (response.get('data') or {}).get('updateRefs'):
        sys.exit(f'Could not replace {branch} at {expected}: {response.get("errors", "no result")}')


def main():
    branch, expected, parent, message, *paths = sys.argv[1:]
    tree = []
    for path in paths:
        with open(path, 'rb') as handle:
            content = base64.b64encode(handle.read()).decode()
        blob = call('POST', 'git/blobs', {'content': content, 'encoding': 'base64'})
        tree.append({'path': path, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})

    base_tree = call('GET', f'git/commits/{parent}')['tree']['sha']
    new_tree = call('POST', 'git/trees', {'base_tree': base_tree, 'tree': tree})
    commit = call('POST', 'git/commits', {'message': message, 'tree': new_tree['sha'], 'parents': [parent]})

    if not commit['verification']['verified']:
        sys.exit(f'Commit {commit["sha"]} is unverified. The branch was not updated.')
    update_branch(branch, expected, commit['sha'])
    print(commit['sha'])


if __name__ == '__main__':
    main()
