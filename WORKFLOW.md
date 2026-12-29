# Indicator development and PyPI releases

## Prepare the checkout

From the repository root, activate a virtual environment and run:

```bash
python -m pip install -e '.[dev]'
python tools/indicator_baselines.py compare
```

## Change an indicator

Before editing existing calculations, [save the output hashes](documentation/indicator_baselines.md#check-exact-output-hashes-during-optimization)
with `compare --write-hashes`. For optimizations and refactors, run
`compare --check-hashes` against that snapshot after each indicator.
Resolve any differences before continuing. Use step 4 for intentional
calculation changes and new indicators.

1. Follow the [indicator development guide](documentation/indicator_development.md).
   Register public exports in both the category and top-level package.
2. Add focused tests and independent evidence for the calculation.
3. Run `python tools/fetchdocstrings.py` and `python tools/generate_type_stubs.py`.
4. For additions or corrections, follow the [baseline review procedure](README.md#correct-a-wrong-indicator-or-add-a-new-one).
   Review candidates outside the repository and verify the exact diff and
   full suite before replacing any approved baseline.
5. Run `python tools/indicator_baselines.py compare` and `./release-check.sh`.

## Clean up each indicator batch

- Start with `git status --short --untracked-files=all`. Use a fresh directory
  from `mktemp -d` for hashes, review copies, test exports and reports. Keep
  these separate from the approved files in `tests/baselines/`.
- After checking the results, remove the disposable files created by this run.
  Inspect ignored output too. Preserve unrelated work and keep evidence still
  needed for a pending review locally. Summarize findings in maintained docs.
- Check that the library, browser and permanent tests work without run files.
  For an authorized commit, select individual paths, then review
  `git diff --cached --name-status` and `git diff --cached --check`. Exclude
  temporary data on every branch. See [clean delivery](AGENTS.md#clean-delivery-for-every-indicator-batch).

## Branches in one checkout

Develop on `dev`. Keep the compiler, archive projects and experimental
workflows there. Use `python tools/prepare_main.py` on dev to review the
selection and add `--check` to test both trees. Follow the
[selective transfer procedure](RELEASE.md#selective-transfer-from-dev-to-main)
for an authorized handoff. Keep permanent regression tests and their reviewed
references on main. Never merge the entire development branch.

## Release

Follow [RELEASE.md](RELEASE.md) for versioning, clean checkout verification,
building and testing the portable wheel and source distribution, and PyPI publication.
