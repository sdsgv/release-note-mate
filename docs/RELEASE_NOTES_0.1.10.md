# ReleaseNote Mate 0.1.10 — early preview

Initial public-release candidate of a small CLI for generating reviewable GitHub release notes.

- Collect merged PRs whose merge commits appear in a base-to-head comparison.
- Group PRs by familiar labels under English/Chinese headings.
- Filter labels and write UTF-8 Markdown files with atomic replacement.
- Handle pagination and bounded retries, with explicit failures for invalid ranges or inconsistent pages.
- Include offline regression tests and a Python 3.10–3.14 Windows/Ubuntu CI configuration.

This tool preserves PR titles; it does not automatically translate content or publish releases. Direct commits without associated PRs are omitted. Cherry-picks and rewritten histories may not be represented as expected. Generated output needs maintainer review.

The local 0.1.0–0.1.9 changelog represents development iterations, not a history of prior public releases. Mark this release as a GitHub pre-release after the configured CI jobs succeed.
