# Publishing an early preview

The commands below describe publication; they have not been run against a public account. Use the actual repository URL and owner. Do not invent a maintenance history or backdate commits. Earlier changelog entries describe local development increments, not previously published releases.

## Validate the exact source being released

```sh
uv run --no-project --with-editable . python -m unittest discover -s tests -v
uv build
uvx --from twine twine check dist/*
```

Install the built wheel into a clean virtual environment outside the source tree, run `release-note-mate --version` and `--help`, and run a small real GitHub comparison. The example in `examples/requests-v2.32.3.md` uses public upstream data; it is not a claim that this project maintains Requests.

## GitHub

1. Create an empty public repository named `release-note-mate` under your account (name availability is not yet confirmed).
2. Commit this project's files with your actual configured Git author identity. The repository starts with the current source; no historical commits are synthesized.
3. Set the remote to the actual repository URL and push the `main` branch.
4. Wait for the configured Actions jobs to pass. Local tests do not replace those results.
5. Review `dist/`, `CHANGELOG.md`, and `docs/RELEASE_NOTES_0.1.10.md`. Create a `v0.1.10` tag and GitHub **pre-release**, attaching the wheel and source archive. The package version itself remains `0.1.10` (not a PEP 440 prerelease).

Example after creating the repository and configuring your identity:

```sh
git add .
git commit -m "Prepare ReleaseNote Mate 0.1.10 preview"
git remote add origin https://github.com/YOUR_ACCOUNT/release-note-mate.git
git push -u origin main
git tag v0.1.10
git push origin v0.1.10
```

Replace `YOUR_ACCOUNT` with the actual owner; do not run the placeholder command unchanged. Check `git remote -v` before adding a remote that already exists.

## Optional PyPI publication

PyPI publication is separate. The package name's availability and account ownership are not established. First claim the appropriate name and configure your own PyPI authentication or trusted publishing. Consider a `0.1.11rc1` package version for testing pre-release behavior; GitHub's pre-release checkbox alone does not make a PyPI version a prerelease.

Never commit a PyPI/GitHub token. Review the built distribution and upload only the intended version. No automatic upload workflow is included, so tagging or pushing the repository cannot accidentally publish to PyPI.

## Remaining owner-specific decisions

- GitHub account/repository URL and authenticated push access.
- Whether to keep the collective contributor copyright notice or add verified copyright holders.
- Whether and when to publish on PyPI; the project currently installs from source or its wheel.
