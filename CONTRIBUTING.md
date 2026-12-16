# Contributing

Thanks for considering a contribution.

## Set up locally

Requires Python 3.10 or newer. The project uses only the Python standard library at runtime.

```sh
uv run --no-project --with-editable . python -m unittest discover -s tests -v
uv build
```

On Windows PowerShell, the same commands work from the project directory.

## Before opening a pull request

- Add or update regression tests for behavior changes.
- Run the full unittest suite and build the source and wheel distributions.
- Update `CHANGELOG.md` for user-visible changes.
- Keep generated release notes as drafts for a maintainer to review.

Please open an issue before making a large or breaking change so scope can be discussed first.

## Reporting a bug

Include the command used, Python version, operating system, expected result, actual result, and a sanitized error message. Never include GitHub tokens or private repository data.
