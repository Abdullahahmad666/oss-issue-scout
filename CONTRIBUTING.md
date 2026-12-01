# Contributing to oss-issue-scout

Thanks for helping! This project helps people make their first open-source contributions, so we try to be a friendly place to make yours too.

## Good ways to help
- **Scoring ideas:** a label or signal that predicts "easy and impactful" better (see `skills/oss-issue-scout/references/scoring.md`)
- **Better claim detection:** phrases people use to claim issues, in any language
- **Skill improvements:** clearer coaching steps, templates, or growth advice
- **Bug reports:** include the command you ran and the output (remove any tokens first)

## Development
No dependencies, just Python 3.10+.

```bash
git clone https://github.com/<you>/oss-issue-scout.git
cd oss-issue-scout
python -m unittest discover tests -v      # offline tests, no network needed
python skills/oss-issue-scout/scripts/find_issues.py --languages python --top 3   # live run (set GITHUB_TOKEN)
```

## Pull requests
1. Open or comment on an issue first for anything bigger than a small fix.
2. Branch from `main`: `git checkout -b fix/<short-name>`.
3. Keep the script **standard library only**, so anyone can run it with no installs.
4. Add or update tests in `tests/test_scout.py`. The scoring functions are pure and easy to test.
5. Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`.
6. If you change how scores work, update `references/scoring.md` too.

## Code of conduct
Be kind and assume good intent. Harassment of any kind isn't tolerated.
