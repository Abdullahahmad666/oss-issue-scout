# Contribution playbook

The general flow that works for most GitHub projects. **The project's own CONTRIBUTING guide always wins** when it disagrees with this.

## 1. Before you write code
- [ ] Read the whole issue and every comment. Is it still open, still unassigned, and has nobody linked a PR?
- [ ] Read `CONTRIBUTING.md`, the PR template and the code of conduct.
- [ ] Check whether the project needs a **CLA** (a bot comments on PRs) or a **DCO** (`git commit -s`).
- [ ] Comment to claim it (see `templates/claim-comment.md`), unless the guide says to just open a PR.
- [ ] For anything bigger than a small fix, wait for a maintainer to confirm your approach.

## 2. Set up
```bash
# Fork on GitHub first (the "Fork" button), then:
git clone https://github.com/<you>/<repo>.git
cd <repo>
git remote add upstream https://github.com/<owner>/<repo>.git
git fetch upstream
git checkout -b fix/<issue-number>-short-description upstream/<default-branch>
```
Install exactly the way the guide or CI does it. Look in `.github/workflows/*.yml` for the real commands, for example:
- Python: `pip install -e ".[dev]"`, `pytest`, `ruff check .`, `pre-commit install`
- JS/TS: `npm ci` (or `pnpm i` / `yarn`), `npm test`, `npm run lint`
- Go: `go test ./...`, `golangci-lint run`
- Rust: `cargo test`, `cargo clippy`, `cargo fmt --check`

**Run the tests once before you change anything**, so you know which failures were already there.

## 3. Make the change
- Keep it **small and focused** on the issue. No unrelated refactors or reformatting.
- Match the surrounding code style.
- Add or update a test that would have failed before your fix.
- Update docs or the changelog if the project keeps one (look for `CHANGELOG.md`, `.changeset/`, `newsfragments/`).

## 4. Commit
Copy the project's style from `git log --oneline -20`. Many projects use Conventional Commits:
```
fix(parser): handle empty input without crashing

Fixes #123
```
Add `-s` if the project requires DCO sign-off.

## 5. Open the PR
```bash
git fetch upstream && git rebase upstream/<default-branch>   # stay current
git push -u origin fix/<issue-number>-short-description
```
Open the PR against the upstream default branch. Fill in the template, include `Fixes #<n>`, say how you tested it, and add screenshots for UI changes. Turn on "Allow edits by maintainers".

## 6. After opening
- Make CI pass. If a failure isn't caused by your change, say so politely in the PR.
- Answer review comments promptly and thank the reviewer. Push fixes to the same branch.
- No reply after about 7 days? Post one polite ping. Don't tag lots of people.
- If it gets closed, ask what you could do differently next time. That still counts as learning.

## Etiquette that gets PRs merged
- Don't ask "can I work on this?" on several issues at once. Finish one first.
- Don't ask to be assigned and then go quiet. If you can't finish, say so and unassign yourself.
- Never open a PR on an issue someone else claimed, unless their claim is stale *and* you asked first.
- Show your reasoning: "I traced it to `foo()` in `bar.py`, which doesn't handle `None`" beats "fixed it".
