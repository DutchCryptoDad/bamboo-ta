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

## Release

Follow [RELEASE.md](RELEASE.md) for versioning, clean checkout verification,
building and testing the portable wheel and source distribution, and PyPI publication.
