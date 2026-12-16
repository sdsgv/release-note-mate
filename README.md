# ReleaseNote Mate

A small Python CLI that turns GitHub pull requests into reviewable Markdown release notes. It groups changes under English/Chinese headings, while preserving PR titles in their original language. No runtime dependencies. Python 3.10+.

**Status:** early preview, version 0.1.10. GitHub and PyPI publication have not been completed.

## Install from a checkout

Run these commands from the project directory:

```sh
python -m pip install .
release-note-mate --version
release-note-mate psf/requests v2.32.2 v2.32.3 -o RELEASE_NOTES.md
```

Prefer an isolated environment for installation. With uv:

```sh
uv venv
uv pip install .
uv run --no-project release-note-mate --help
```

Public repositories can be used without credentials, subject to GitHub rate limits. For authenticated requests, set `GITHUB_TOKEN` locally. Do not commit it. Use the minimum permissions needed to read the target repository.

```sh
export GITHUB_TOKEN=your_token
```

Windows PowerShell:

```powershell
$env:GITHUB_TOKEN = "your_token"
release-note-mate psf/requests v2.32.2 v2.32.3 -o RELEASE_NOTES.md
```

To run directly from source without installation:

```sh
PYTHONPATH=src python -m release_note_mate psf/requests v2.32.2 v2.32.3
```

PowerShell equivalent:

```powershell
$env:PYTHONPATH = "src"
python -m release_note_mate psf/requests v2.32.2 v2.32.3
```

## What the range means

The head ref must be identical to or ahead of base. The CLI fetches all comparison commit pages, then looks up associated PRs. It includes only merged PRs targeting the requested repository whose `merge_commit_sha` appears among those commits. PRs are deduplicated and ordered by number.

This is commit-based selection, not a merge-date search. Direct commits and changes without an associated PR are omitted. Cherry-picks, rewritten history, GitHub association behavior, or missing merge-SHA metadata can omit a change; review the generated draft against the repository before publishing. Moving branch refs during pagination can invalidate a run; release tags or immutable commit SHAs are preferable. The program detects repeated commit pages and changed totals, but cannot detect every possible concurrent ref change.

The CLI performs at least one API request per unique commit, so large ranges can exhaust GitHub rate limits. Temporary errors are retried up to three times. Server-requested waits longer than 10 seconds stop the command with a message. The timeout is per request, not a deadline for the entire run.

## Labels and options

| Section | Recognized labels |
| --- | --- |
| Features / 新功能 | `feature`, `enhancement`, `feat` |
| Fixes / 修复 | `bug`, `fix`, `bugfix` |
| Documentation / 文档 | `documentation`, `docs` |
| Maintenance / 维护 | `maintenance`, `dependencies`, `chore` |
| Other changes / 其他变更 | No matching category |

The first matching section wins. Label matching trims surrounding whitespace and ignores case. Include filters use OR; any exclude match wins. Empty filters are ignored. To omit `skip-changelog`, pass it explicitly; exclusion is not enabled by default.

```text
release-note-mate OWNER/REPO BASE HEAD
  -o, --output PATH           Write UTF-8 Markdown (default: stdout)
  --include-label LABEL       Include matching PRs (repeatable)
  --exclude-label LABEL       Exclude matching PRs (repeatable)
  --token TOKEN               GitHub token; prefer GITHUB_TOKEN instead
  --timeout SECONDS           Positive finite per-request timeout (default: 20)
  --version                   Show installed version
```

Only PR titles and links are included. The tool does not translate content, publish releases, or automatically determine breaking changes. [See a real Requests example](examples/requests-v2.32.3.md).

File output uses a same-directory temporary file and `os.replace`; the destination directory must already exist. Ordinary write/replacement errors preserve the existing destination. This is not a guarantee against power loss or unusual network filesystems. Review contributor-authored content and sanitize rendered Markdown as appropriate for your renderer.

Exit codes: `0` success, `1` API/file error, `2` invalid arguments.

## Development and publication

```sh
uv run --no-project --with-editable . python -m unittest discover -s tests -v
uv build
```

Tests mock GitHub and run offline. The CI configuration covers Python 3.10–3.14 on Ubuntu and Windows; local validation does not establish that those remote jobs have passed. See [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md), [the publication checklist](docs/RELEASING.md), and the [DeepSeek Harness handoff prompt](docs/DEEPSEEK_HARNESS_PUBLISH_PROMPT.md).

Once the public repository exists, use its Issues tab for bugs and Pull requests tab for contributions. MIT licensed. See [LICENSE](LICENSE). The current license file uses a collective contributor notice; verify the appropriate copyright holder(s) before publication.

## 中文说明

这是发版说明草稿生成器：按两个 Git ref 之间的合并提交选择 PR，按标签归类，输出中英双语栏目。PR 标题保留原文，需要维护者审核；目前不自动翻译、不发布版本，也不会列出未关联 PR 的直接提交。首次使用建议选择小范围的固定 tag，并通过 `GITHUB_TOKEN` 降低匿名请求限流的影响。
