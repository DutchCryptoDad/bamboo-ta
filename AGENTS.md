# Repository Guidelines

## Project Structure & Module Organization

`bamboo_ta/` contains the Python package. Indicators are grouped by domain in `candles/`, `cycles/`, `momentum/`, `trend/`, `volatility/`, `volume/`, and `utility/`; shared calculations belong in `bamboo_ta/utils.py`. Package exports are maintained in each category's `__init__.py` and the top-level `bamboo_ta/__init__.py`. JSON OHLCV fixtures live in `bamboo_ta/data/`, images in `bamboo_ta/images/`, and generated/reference documentation in `documentation/`. `tools/test_indicator.py` and `tools/test_all_indicators.py` provide the test harnesses. `tools/indicator_baselines.py` verifies the authoritative calculation corpus and manifest under `tests/baselines/`; its review workflow is documented in `documentation/indicator_baselines.md`. Property contracts live in `tests/test_property_contracts.py`, and `tools/benchmark_indicators.py` owns reproducible runtime/memory measurements. `release-check.sh` is the complete local release gate. Packaging is defined by `pyproject.toml` and `setup.py`. See `RELEASE.md` for PyPI publication.

`tools/generate_type_stubs.py` owns the PEP 561 files under `bamboo_ta/`. It derives
indicator modules, package exports, and dynamic accessor methods from the same
authoritative public registry as the tests. Generated `.pyi` files must not be
edited manually.

## Build, Test, and Development Commands

- `python -m pip install -e .` installs the package in editable mode.
- `python tools/test_indicator.py relative_strength_index 1d` exercises one exported indicator against a bundled timeframe fixture.
- `python -m bamboo_ta.trend.supertrend` runs an indicator module's local smoke-test hook.
- `python tools/test_all_indicators.py` exercises every public indicator and fails on
  registry, calculation, or result-contract errors.
- `python tools/indicator_baselines.py compare` checks all reviewed direct,
  accessor, and pipeline calculations without rewriting expected values.
- `BAMBOO_TA_HYPOTHESIS_PROFILE=ci python -m pytest -q tests/test_property_contracts.py`
  runs the bounded generated edge-contract suite; use profile `full` manually.
- `python tools/benchmark_indicators.py run --profile quick --output /tmp/bamboo-ta-quick.json`
  measures representative direct, accessor, and pipeline runtime/memory.
- `python tools/generate_type_stubs.py` updates registry-derived typing metadata;
  `python tools/generate_type_stubs.py --check` reports drift without writing.
- `./release-check.sh` runs the complete local calculation, documentation,
  benchmark, wheel, and installed-artifact release gate.
- `bta-test-indicators ...` and `bta-test-all-indicators` run the package-owned
  equivalents installed by wheels.
- `python -m build --wheel` creates a pure-Python wheel in `dist/`.
- `python -m build` creates the source distribution and portable wheel for PyPI.

Install development tooling with `python -m pip install -e '.[dev]'` before building or testing.

After adding, removing, renaming, or changing the signature of a public
indicator, register it first and then run `python tools/generate_type_stubs.py`.
Commit the resulting stubs. `release-check.sh` runs `--check` and inspects the
portable wheel for the generated stubs and `py.typed`.

## Coding Style & Naming Conventions

Use Python 3.10+, four-space indentation, type hints, and `snake_case` for modules, functions, and parameters. Indicators are Series-first APIs. Validate inputs with `verify_series()`, normalize offsets with `get_offset()`, and support `offset`, `fillna`, and preferably `prefix`. Reuse helpers from `bamboo_ta.utils`; use `apply_offset_and_fill()` for Series and `finalize_dataframe()` for DataFrames. Name outputs with parameters, such as `RSI_14`. Prefer vectorized pandas/NumPy operations and preserve intentional warm-up NaNs. Preserve existing indicator implementations and manual docstring formatting outside the requested change. Follow [the indicator development guide](documentation/indicator_development.md) for the complete indicator and docstring contract.

## Testing Guidelines

Every indicator module should expose `test()` and an `if __name__ == "__main__": test()` hook. Use fixtures under `bamboo_ta/data/`, test offset/fill behavior and output names, and compare calculations with a documented analytical or third-party baseline. Apply the independent validation profiles below. No repository-wide coverage threshold is configured.

Run `python tools/indicator_baselines.py compare` before and after changes to an
indicator, shared utility, input binding, accessor, or pipeline. Treat
`tests/baselines/indicator_baselines.json.gz` and
`tests/baselines/indicator_baseline_manifest.json` as reviewed reference
artifacts: the normal comparison command is read-only and checks values, NaN
positions, indexes, names, columns, signatures, parameters, provenance, and ATR
identity.

Before editing an existing indicator or shared calculation, save the current
output hashes in a fresh temporary directory. For behavior-preserving changes,
check them after each indicator before moving on, in the same environment.

```bash
review=$(mktemp -d)
python tools/indicator_baselines.py compare --write-hashes "$review/before.json"
# Make one change, then run this check after each edit.
python tools/indicator_baselines.py compare --check-hashes "$review/before.json"
```

Both commands run the numeric checks with absolute tolerance `1e-9` and zero
relative tolerance. Investigate every unexpected hash change, even within
tolerance. Keep snapshots out of Git. For intentional corrections or additions,
use the review procedure below and verify that only expected outputs change.

Do not regenerate a baseline merely to make a changed formula pass. When a
reference update is justified, first write review copies outside the repository:

```bash
python tools/indicator_baselines.py generate --review \
  --output /tmp/indicator_baselines.json.gz \
  --manifest-output /tmp/indicator_baseline_manifest.json
```

Review the manifest diff and validate the calculation against an independent
analytical or third-party source before replacing the authoritative files. New
indicators require the same independent validation before their baseline is
accepted. Never alter the intentional ATR/TR variants recorded in
`documentation/atr_variants.md`; see `documentation/indicator_baselines.md` for
the complete workflow.

If a saved result is discovered to be wrong, treat the baseline as a snapshot,
not as mathematical truth: add independent expected-value evidence and a
focused regression test before changing the formula. Generate candidates under
`/tmp`, then run `tools/indicator_baselines.py diff --expect-changed <name>` for a
correction or `--expect-added <name>` for a new indicator. Promote candidates
only when the reported set is exact and the complete candidate comparison and
test suite pass. Follow the copy-pasteable procedure under "Correct a wrong
indicator or add a new one" in `README.md`.

Property tests supplement rather than replace exact baselines. Add domain-aware
properties or a reviewed exclusion; never impose a false universal invariant.
Run benchmarks only after correctness gates pass, compare results on equivalent
machines/environments, and keep generated benchmark history out of packages.

## Commit & Pull Request Guidelines

Recent history favors imperative subjects, often with Conventional Commit prefixes such as `feat:`, `refactor:`, and `chore:`. Keep commits focused. Pull requests should explain the indicator or behavior changed, identify the validation baseline, list exact commands run, and link relevant issues. Include screenshots only for browser, image, or documentation-rendering changes.

## New indicators, ports and corrections

Use the [Bamboo TA skill](.agents/skills/bamboo-ta/SKILL.md) for indicator,
compatibility and release work. Its [module template](.agents/skills/bamboo-ta/assets/indicator.py.tmpl)
and [test template](.agents/skills/bamboo-ta/assets/test_indicator.py.tmpl)
are runnable examples when copied and registered. Keep all source code,
docstrings, tests, release notes and repository guides in English.

- Check the registry for an existing equivalent. Record the source, version,
  attribution and permitted reuse, analytical formula, seed, smoothing,
  rounding, missing values, warm-up, parameter bounds and candle availability.
  For Pine ports follow section 8.1 of the indicator development guide.
  Preserve source-specific ATR/TR semantics. Prefer shared internal helpers
  over duplicated calculations. Keep external TA packages out of runtime code.
- Name the file and function identically. Add the category import and
  `__all__` entry. Verify package re-export, input binding, typed stubs and
  supported accessor/pipeline routes. Check coverage by indicator name.
  Update current counts and changelog where relevant. Preserve historical counts.
- Make new candle calculations causal by default. Keep the existing adapter
  for keyword-only `lookahead`, offset, fill and prefix. Apply each option
  once. Expose confirmed signals on the first knowable bar. Separate future
  projections from history. Reject unsupported safe modes explicitly.
- Preserve existing parameters, order, defaults, labels and output types.
  Keep Ichimoku `tenkan` and `kijun` and the separate Stochastic RSI windows.
  Register true aliases through the existing metadata. Ignore null aliases,
  accept equal values and reject conflicts. Exercise forwarded signature
  defaults and verify `parameter_aliases()` prevents duplicate search dimensions.
- Test default and non-default values against independent evidence. Cover
  short, constant and missing data, zero denominators, nullable Float64,
  duplicate labels, timezone-aware indexes and non-mutation. Reject mismatched
  Series indexes. Exercise offset, fill and prefix interactions, repeated
  pipeline calls and relevant dependencies. Check safe results on truncated
  inputs and modified future suffixes. Verify confirmation boundaries.
- Include a module smoke hook and independently executable examples. Document
  formula, source, first usable candle, parameter defaults and exact outputs.
  Run both `tools/validate_indicator_docstrings.py` and
  `tools/validate_indicator_examples.py` with Python before regenerating
  documentation and stubs. Run `python -m pytest -q` and the baseline checks
  above. Test supported dependency floors and current versions when affected.
  Document deliberate compatibility changes in the migration guide and test
  downstream signals and caches where relevant.

## Clean delivery for every indicator batch

Apply this rule to single indicators and whole batches, including work on
`dev`. Keep disposable development output out of every Git commit, GitHub
branch, tag and release. Follow [the cleanup checklist](WORKFLOW.md#clean-up-each-indicator-batch)
even when the user has not requested a commit.

1. Before running tools, record existing changes and choose a fresh temporary
   directory outside the checkout. Use an ignored `projects/<project>/local/`
   directory only where a tool needs it. Keep raw exports, downloaded source,
   generated conversion drafts, before/after hashes, candidate baselines,
   comparison files, run manifests, validation reports, logs, benchmarks and
   test builds there. Do not add a per-batch project archive to Git.
2. Keep the library, reusable tools, permanent tests, required fixtures,
   approved regression corpus and manifest, typing files, maintained docs
   and required attribution. Retain only source metadata that reproducible
   checks or licensing require. Keep one-off source lists and generated
   studies local. Standard tests must work without the temporary files.
3. After verification, delete disposable outputs created by this task by
   default. Preserve user files, pre-existing work, unresolved evidence and
   explicitly requested deliverables outside the publication set. Report
   anything retained and why. Never use broad cleanup or delete an entire
   shared work directory.
4. Stage explicit paths only. Inspect the staged diff and every outgoing
   commit, including compressed content. Stop if run artifacts are present,
   even if a later commit removes them. Before transfer to `main` inspect the
   complete candidate diff. Before publication inspect both distribution archives.
   Git ignore rules alone cannot protect tracked files or package contents.

## Selective releases

Use the existing repository. Keep the compiler, studies and conversion
workflows on `dev`. Run `python tools/prepare_main.py --check` there and
review additions, changes and explicit removals in the preview. Maintain
`ci/main-files.txt` for permanent support files and tests. Include approved
indicator modules and stubs through the baseline manifest. Preserve necessary
references, notices and regression checks. Never merge all of dev into main.
Follow RELEASE.md for the authorized patch handoff and release checks.
Do not switch branches, apply the patch, commit, push or publish without
authorization for the corresponding action.

## Development Roadmap

Maintain the private **Bamboo TA — Development Roadmap** (project 1, view 2)
kanban board for ongoing Bamboo TA work. Use GitHub CLI with the following
identity check immediately before every board read or write, including
verification reads. Run it in the same environment as the board command.

```bash
test "$(gh api --hostname github.com user --jq '.login + " " + (.id | tostring)')" = "DutchCryptoDad 91734122"
```

- Proceed only on exit code zero. Stop board operations and report the
  blocker if authentication fails, the identity differs or access is missing.
  A Git push identity, browser session or MCP login cannot verify the CLI.
  Never print tokens. Confirm the private project owner, number (1) and title
  before editing. Keep personal data, local paths and run artifacts off cards.
- At the start of development work, find the matching card or linked issue.
  Reuse it or create a private draft if missing. Write in English. Respect
  read-only requests and explicit limits on external changes.
- Update the card when work changes phase and at handoff. Use Backlog for
  deferred work, Research for investigation, Ready for approved work awaiting
  implementation, In Progress for active implementation, Validation for
  checks and Completed only when the agreed scope has passed its checks.
  Record blockers and remaining work. Keep unfinished cards open.
- Maintain Priority, Release version, Indicator category, Validation level,
  Complexity and Deadline when known. Record only verified validation levels.
  Verify each update on GitHub and report any unsynced changes. Board upkeep
  does not authorize public issues, commits, pushes or releases.

## Git identity and privacy before every push

Apply these checks on **every branch and tag**, including main and dev.
The standing safety requirement does not authorize a commit, push, merge,
tag or package publication. Use the user's requested branch. Do not infer
a permanent main target from a previous task.

1. Inspect status and existing staged changes. Preserve unrelated work.
   Confirm the requested target and the exact HTTPS push URL
   `https://github.com/DutchCryptoDad/bamboo-ta.git`. Run
   `python tools/check_push.py --account` before committing for a push and
   again before pushing. It checks the Git credential against GitHub's
   authenticated user endpoint. Require DutchCryptoDad, account ID 91734122.
   A browser or MCP login alone cannot establish the Git push identity.
2. Require Git author and committer **DutchCryptoDad** with the address
   `91734122+DutchCryptoDad@users.noreply.github.com`. Review staged paths and
   content, including decompressed data, file metadata, examples and notices.
   Run `git diff --cached --check` and `python tools/check_push.py --staged`.
   Inspect messages, tags, co-author trailers and all outgoing commits,
   including intermediate commits whose files were later deleted. Exclude
   personal names, addresses, local paths, private project identifiers,
   credentials, caches, session files and generated local artifacts. Never
   print secrets or include private identifiers in a denylist committed to Git.
3. Install the local pre-push check in each checkout with
   `python tools/check_push.py --install`. It copies the reviewed script
   into Git's local hooks directory. It leaves a different hook untouched.
   Verify the installed copy is current before pushing. If hooks conflict,
   preserve them and resolve the integration before pushing. Never bypass
   verification. Automated checks supplement a manual privacy review.
4. Fetch and check the remote branch, review the exact outgoing range,
   confirm the intended commit and push only the authorized ref. Stop on
   identity mismatch, failed verification, unexpected divergence, unreviewed
   sensitive content or missing access. Avoid force pushes. Verify the remote
   SHA and GitHub author and committer attribution after pushing. Report
   the branch, commit link, checks, outstanding changes and any limitations.

## Release handoff

Follow [RELEASE.md](RELEASE.md) for calendar versions (`YYYYMM` and optional
monthly revision), clean-commit validation, the portable wheel and source
archive. Run `./release-check.sh` for releases. Use `python -m build` for the
actual distribution files and verify them with Twine and an isolated install.
Record checksums. GitHub authorization and PyPI authorization are separate.
Verify the DutchCryptoDad publishing account and project rights on each
registry before any approved upload. Verify TestPyPI first, reuse the exact
files for production and retain prior releases. Tag only the tested commit
when authorized. Do not change external strategy environments implicitly.

## Independent indicator validation

Use the [validation framework](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-validation-framework/README.md) before accepting reference changes.
Record independent expected values, input identity, source settings, precision,
excluded history, first valid row, exact event alignment and closed-bar tests.
Select the profile by evidence source before examining results.

- `regression` protects approved outputs and closed-bar checks at absolute
  tolerance `1e-9` and zero relative tolerance. Preserve exact SHA-256 checks.
- `mathematical` checks independent formulas at `1e-9` absolute and zero
  relative tolerance. Run `python tools/validation_pilot.py` for the fixed pilot.
- `external` compares TradingView or third-party numeric references using
  `abs(actual - expected) <= 1e-8 + 1e-10 * abs(expected)`. Record the source,
  profile, precision and scope. Use `--profile external` with the CSV validator.

Require exact timestamps, missing positions, trend directions, crossovers
and trade events under all profiles. List discrete float outputs in `signals`
and sparse chart markers in `presence`. Check decision boundaries separately.
Do not shift signals to obtain agreement. Document confirmation offsets.
For a new indicator, obtain independent evidence before approving the first
baseline. Missing evidence stays pending. For a correction, review the
intentional diff and preserve every unaffected hash. Never use the external
budget to approve regression drift.

Keep raw exports and generated reports local. Treat insufficient precision, missing references
and unconfirmed timing as open findings. Report visual review separately.
The analytical release pilot cannot certify TradingView parity.

## Automated Pine Script validation

Use the [automated Pine project](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/automated-pine-script-validation/README.md)
for registered ports. Review source rights, exact version, hash, input settings
and every plot before executing local code. Run the independent formula,
unchanged archive and diagnostic studies separately. After reviewing the
baseline candidate run `python tools/validate_pine.py --archive "$ARCHIVE"`.
Pass `--hashes "$review/before.json"` for behavior-preserving changes.
Check both engines for timing leaks and disclose every failed or open case.
Do not promote a catalog citation, constant flag or external runtime match
to native TradingView verification. Keep optional engines out of the wheel.

### Precision for new and existing indicators

For a **new indicator** use the four-decimal rule in every initial numeric
reference comparison. Set `"new_indicator": true` on each new CSV case or
pass `new_indicator=True` to the comparison helper with the mathematical
or external profile. The compiler applies this to new pilot mappings.
An otherwise out-of-budget continuous value is acceptable when the signed
values truncated toward zero to four decimal places agree. For example,
3.12345678 and 3.12349876 both give 3.1234. Keep full precision in the
calculation and record the original difference and acceptance reason.
Require at least four documented decimal places. Unknown precision stays open.
Compare timestamps, missing positions, discrete signals and transitions
exactly. Test decision boundaries separately. Never shift events for a match.

For **changes to existing indicators** omit the new-indicator flag. Require
unchanged output hashes for behavior-preserving edits and retain the
regression checks at absolute 1e-9 and relative zero. A new approved baseline
also receives this protection. The four-decimal rule cannot authorize an
existing-output change, baseline replacement or timing exception.

## Compiler verification decisions

Follow [compiler verification decisions](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-compiler-verification-framework/README.md#reviewed-outcome).
Keep raw measurements, reviewed decisions and coverage separate. A PineTS
difference requires the reviewed version, exact mismatch pattern, confirmed
independent formula and a reproduced alternative. New mismatches stay blocking.
Keep initial history and reference hashes, test generated code and both graphs,
and rerun local native exports and the archive after runtime changes.
Follow the [closure checks](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/pine-compiler-verification-framework/README.md#closure-checks)
for active and flat controls. Keep the formula coverage verdict distinct
from the overall decision. A binary64 transport check or a matching subset
of a companion export cannot certify unknown precision or missing history.

## Cumulative validation levels V0 through V5

Follow [indicator validation levels](documentation/validation_levels.md) for each new
indicator, Pine port and strategy configuration. Record the attained level
and missing evidence in the review. Use V0 for conversion, V1 for technical
and causal checks, V2 for independent mathematics, V3 for an independent
engine, V4 for reviewed TradingView data and V5 for exact strategy events,
positions and causal replay. V5 denotes a production candidate only.

Require at least V2 for a new indicator using
`python tools/validation_levels.py "$manifest" --require V2`. Combine matching
manifests for higher levels. Do not skip stages, hide failures, reuse stale
evidence or promote incomplete output mappings. Preserve the three
comparison profiles, exact signals, baseline checks and SHA-256 checks.
Review defaults and alternate parameters separately. Existing indicators
do not inherit new ratings from a successful regression run.

## Indicator documentation and call parity

Use the public registry as the checklist, including aliases and modules with
multiple exports. Keep Python names in snake_case, annotate parameters and
returns, use descriptive variables, explain non-obvious timing and preserve
the public signature, labels and existing aliases. Format touched indicator
modules with Ruff at 100 columns. Review the rendered help for algorithm,
source, defaults, exact output meanings, first usable bar and confirmation
timing. A leading zero is not proof of signal readiness.

Give every function independent numbered examples for a direct call, a
`df.bta` call and an `IndicatorPipeline` call with a named result retrieved
via `get_result`. Show the required input preparation in the common preamble.
Verify column selection for tables, tuple unpacking and non-tabular results
where applicable. Check completion, both help routes, signatures and aliases.
Run both docstring and example validators, regenerate the README and reference
with `python tools/fetchdocstrings.py`, check generated stubs and run
`python -m pytest -q tests/test_indicator_quality.py tests/test_documentation_generation.py`.
Retain the full test, baseline and exact hash gates. Review explanations
manually as execution alone cannot validate prose.
