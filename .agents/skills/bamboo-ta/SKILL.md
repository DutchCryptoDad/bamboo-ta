---
name: bamboo-ta
description: Develop, port, optimize and validate Bamboo TA indicators, review calculation baselines, or prepare authorized Bamboo TA GitHub and PyPI releases. Use for this repository and its public Python API. Excludes general trading strategy research.
---

# Bamboo TA

Work from the repository root. Read `AGENTS.md` and the nearest applicable
instructions. Treat review, edits, commits, pushes and publication as distinct
actions. Stay within the requested scope.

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

## Indicator work

1. Read `documentation/indicator_development.md` and the relevant category.
   Record the source version, formula, smoothing and seed, input order,
   minimum history, outputs, timing and independent expected data. For a Pine
   port, trace each series through the confirmation candle. Record omissions
   and limitations. Do not claim parity from a visual resemblance.
2. Run the pre-edit hash capture in `AGENTS.md`. Keep the same interpreter,
   dependency versions and data for the comparison. For an addition or
   correction also generate a temporary pre-edit review corpus as described
   in `documentation/indicator_baselines.md`.
3. For a new function copy [module](assets/indicator.py.tmpl) and
   [tests](assets/test_indicator.py.tmpl) into the chosen category and tests
   directory. They are a working example, excluded from discovery. Replace
   `example_midrange`, `MIDRANGE`, the calculation, source, options, expected
   values and examples. Keep only applicable inputs. Never ship this example
   as a new indicator. For multiple outputs follow the frame contract in the
   development guide. For an existing function preserve its signature.
4. Register the category import and `__all__`. Verify the package, category,
   module, accessor and pipeline. The adapter supplies the public keyword-only
   policy. Review `bamboo_ta/_options.py` for reductions, retrospective outputs
   and aliases. Check `tests/property_metadata.py` for relevant properties.
5. Test the reference values and first valid row, then the contract matrix
   in `AGENTS.md`. Run the docstring and example validators, regenerate
   documentation and stubs, and inspect the diffs. Exercise the installed
   command examples from `documentation/Development-Tools.md`.
6. Compare after each indicator. Preserve every unaffected hash. For a
   correction or addition use the exact candidate diff and independent
   evidence workflow in `documentation/indicator_baselines.md`. Test the
   candidate in an isolated copy before promotion. Preserve frozen historical
   fixtures. Run the full suite and the authoritative comparison afterward.
7. For optimization, benchmark identical inputs, parameters, modes and
   hardware after establishing correctness. Report before and after timings,
   changed hashes, validation scope and any limits to reference parity.

## Delivery

Apply the clean delivery rules in `AGENTS.md` and the batch cleanup checklist
in `WORKFLOW.md` after every indicator task, including on dev. Remove this
run's disposable snapshots, reports and scratch files after verification.
Preserve approved baselines and required source attribution. Check staged
paths, outgoing history and release contents for accidental inclusions.

For Git operations follow the identity and privacy section of `AGENTS.md`
before committing and before every push, including tags. A request to edit
documentation does not authorize publication. For a release use `RELEASE.md`
and check the version against the registry. Keep the same wheel and source
archive through both publication stages. Verify each registry separately.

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

## Cumulative validation levels V0 through V5

Follow [indicator validation levels](../../../documentation/validation_levels.md) for each new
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
