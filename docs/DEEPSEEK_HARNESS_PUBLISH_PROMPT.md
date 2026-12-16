# DeepSeek Harness handoff: publish ReleaseNote Mate 0.1.10

Copy the prompt below into DeepSeek Harness while its working directory is the `release-note-mate` project directory. The project is prepared locally but has no commit, no remote, and no GitHub release. Do not assume any account is the intended GitHub owner; the owner is a required value in the prompt.

## Copy-paste prompt

```text
Publish the existing ReleaseNote Mate project as a GitHub public preview release. Work only inside the current release-note-mate project directory.

Target GitHub owner/account: [FILL IN THE EXACT GITHUB USERNAME OR ORGANIZATION]
Repository name: release-note-mate
Visibility: public
Release tag: v0.1.10
Release type: GitHub pre-release
Do not publish to PyPI.

Before any remote mutation:
1. Inspect the repository status, current branch, project files, version, README, LICENSE, validation record, release notes, CI workflow and built distributions. Do not discard or overwrite project files.
2. Confirm the exact target owner and repository URL. Check whether the remote already exists. If it exists and is nonempty, stop without pushing or changing it; report the URL and current state. Never force-push.
3. Check available GitHub authentication with the supported GitHub CLI or configured Git remote authentication. Do not ask me to paste a token, and never print, copy, store or commit credentials. If no valid auth is available, stop with instructions to authenticate.
4. Confirm the Git author name/email to use with me if not already configured and clearly attributable. Do not invent a real person's identity or claim a maintenance history. The project's changelog versions 0.1.0–0.1.9 are local development iterations, not public releases.
5. Review the LICENSE holder and repository owner with me before publication if they do not clearly match. Do not silently change legal ownership.

Then, if the target is an empty repository or does not exist and authentication is ready:
6. Run the full unit suite: `python -m unittest discover -s tests -v`; build source and wheel with `uv build`; run `uvx --from twine twine check dist/*`; install the wheel in an isolated temporary environment and check `release-note-mate --version` and `--help`. Stop and report any failure.
7. Review `docs/RELEASE_NOTES_0.1.10.md`, `docs/VALIDATION.md`, and `examples/requests-v2.32.3.md`. The example uses public Requests data and is not a claim that we maintain Requests.
8. If the repository does not exist, create an empty public repository under the exact target owner. If it exists and is empty, use it as-is. Add the matching `origin` only if none exists; never replace an unrelated remote without asking.
9. Create one truthful initial commit on `main` from the current project files if needed. Do not backdate commits or fabricate prior activity. Push `main` without force.
10. Wait for GitHub Actions CI and report its actual status. Do not create a release until all required CI jobs pass.
11. After CI passes, create and push tag `v0.1.10`, then create GitHub Release `v0.1.10` marked as a pre-release using `docs/RELEASE_NOTES_0.1.10.md`. Attach `dist/release_note_mate-0.1.10-py3-none-any.whl` and `dist/release_note_mate-0.1.10.tar.gz`. Do not upload to PyPI.
12. Verify and report the exact repository URL, commit SHA, tag, release URL, CI result and uploaded asset names. If any step cannot be completed, stop at that point and report precisely what remains. Never claim publication succeeded without checking GitHub.
```

## Prepared project materials

- Project overview and usage: `README.md`
- Contribution process: `CONTRIBUTING.md`
- Change history: `CHANGELOG.md`
- Release notes: `docs/RELEASE_NOTES_0.1.10.md`
- Build, test and real API validation: `docs/VALIDATION.md`
- Detailed publication checklist: `docs/RELEASING.md`
- Real public-repository output example: `examples/requests-v2.32.3.md`
- CI workflow: `.github/workflows/ci.yml`
- Built distributions: `dist/`

No GitHub owner/account is filled into this handoff. Put the account you intend to publish under in the prompt before submitting it to Harness.
