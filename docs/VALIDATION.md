# Local release validation — 0.1.10

## Executed successfully

Environment: Windows, CPython 3.12.15, uv 0.13.6. Results below are local results, not GitHub Actions results.

- 22 permanent unittest cases passed against source code.
- Built both source archive and pure-Python wheel with `uv build`.
- `twine check` passed for both distributions.
- Installed the wheel without fetching dependencies into a project-local clean virtual environment.
- Installed `release-note-mate --version` reported `0.1.10`; `--help` completed successfully.
- All 22 tests also passed against the installed wheel package.
- Real unauthenticated GitHub comparison: `psf/requests`, `v2.32.2` to `v2.32.3`, selected PRs **6716, 6721, 6724**. Output: `examples/requests-v2.32.3.md`.
- Repeated the PR collection using the installed wheel and independently fetched the upstream `v2.32.3` GitHub release. Confirmed its tag and references to PRs 6716 and 6724; PR 6721 is the upstream version/release PR included by this tool's commit-based rule.

The example belongs to the Requests project and is not a claim of maintaining Requests.

## Corrections during preparation

Fixed selection of PRs whose merge commit was outside the range, HTML escaping, loss of backticks in refs, repeated API pages, malformed commit records, and unsupported behind/diverged comparisons. Added UTF-8 output and a version flag. Corrected an initially faulty incomplete-page test fixture: query parameters must be parsed, because `page=1` also appears inside `per_page=100`.

## Not yet verified or completed

- The Ubuntu/Windows Python 3.10–3.14 CI matrix is configured but has not run on GitHub.
- Private repository permissions, authenticated rate limits, merge strategy variations, cherry-picks, and moving branch behavior have not all been tested against live repositories.
- No PyPI package has been uploaded; name availability is unconfirmed.
- Local Git was initialized on `main`, without fabricated commits. Git author name/email and GitHub token are not configured in this environment; `gh` is unavailable.
- Agent browser navigation to GitHub login timed out and did not render the login form. No public repository or release was created.
- Confirm actual copyright holders before publication; the license currently uses the existing collective contributor notice.

Use `docs/RELEASING.md` to finish publication with an authenticated account and actual repository URL.
