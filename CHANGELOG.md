# Changelog

## 0.1.10

- Add permanent unit and regression tests plus Python 3.10–3.14 CI and package-build workflow.
- Include only merged PRs whose merge commit is part of the compared range and whose base repository matches the target repository.
- Validate GitHub comparison status and reject malformed or repeated paginated records.
- Escape HTML in contributor titles and render refs in variable-length Markdown code spans.
- Add a `--version` option and force UTF-8 CLI output where supported.

## 0.1.9

- Validate merged PR numbers before collecting them and return PRs in deterministic numeric order.
- Ignore whitespace-only include and exclude label filters instead of treating them as real labels.

## 0.1.8

- Write output to a temporary file in the destination directory and replace the target only after a complete, flushed write.
- Remove temporary output if writing or replacing the destination fails.

## 0.1.7

- Remove non-printable characters from rendered refs and reject boolean PR identifiers that Python otherwise treats as integers.
- Order PRs deterministically by number and title when numbers are equal or unavailable.

## 0.1.6

- Reject NaN and infinite timeout values in both the CLI and GitHub client before network requests.

## 0.1.5

- Respect GitHub Retry-After dates and rate-limit reset times rather than retrying early after an arbitrary capped delay.
- Explain when the required wait exceeds the bounded automatic retry window.

## 0.1.4

- Fetch every page of pull requests associated with each commit, preventing missing PRs when one commit is linked to more than one API page.

## 0.1.3

- Retry transient GitHub failures and rate limiting up to three times with bounded backoff.
- Validate repository names and reject empty refs before making API calls.
- Avoid duplicate pull request API requests for repeated commit SHAs.

## 0.1.2

- Keep contributor supplied pull request titles on one line and escape Markdown syntax before rendering.
- Sanitize release refs and build pull request links from validated repository and PR number fields.
- Handle malformed PR number values without crashing release note rendering.

## 0.1.1

- Fetch all pages of commits from GitHub comparisons instead of silently limiting release notes to the first page.
- Report incomplete comparison results with a clear error.

## 0.1.0

- Initial CLI for collecting merged pull requests and rendering categorized Markdown release notes.
