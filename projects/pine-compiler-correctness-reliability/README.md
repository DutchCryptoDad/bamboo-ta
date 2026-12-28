# Compiler reliability checks

Follow the [converter guide](../local-pine-script-compiler/README.md)
for generation and the [verification framework](../pine-compiler-verification-framework/README.md)
for independent evidence. The ignored local directory in this project is the
default destination for surveys, bulk trials and single conversions.

## Changes and controls

- Both default conversion and --signals extract supported calculations,
  alerts, markers and conditional color predicates. A nested predicate
  includes its parent branch conditions. Plot names stay reserved even
  when a fill contains plots or an alert has the same title. Inspect
  plan.json for output kinds and omissions. Unsupported dynamic alerts
  and outputs beyond the 128-output limit require review.
- SMA, WMA, population standard deviation and RSI count valid intermediate
  observations. Restore the original bar axis after calculation. Warm-up
  stays missing and RSI differences span gaps. Input OHLCV bars must still
  be finite. HMA uses integer half-length and floor square root for its
  final window, including length 14 where the final window is three.
- The verifier compares generated code with plain and optimized graphs,
  independent scalar calculations and eleven Bamboo TA indicators. It
  checks shortened inputs, modified future bars and deliberate faults.
  Existing outputs require absolute 1e-9, zero relative tolerance and
  identical hashes. The [precision policy](../indicator-validation-framework/README.md#precision-for-new-and-existing-indicators)
  applies to new numeric comparisons. Signals and missing positions stay exact.

## Compatibility of direct plots

Use `python tools/pine_compiler.py replay-direct --archive "$ARCHIVE" --previous "$PREVIOUS"`
for a prior trial with direct outputs. The command compares columns by name,
values, type, index and missing positions using the current runtime for both
parsers. It cannot establish agreement with a prior runtime. Exit 1 indicates
an incomplete comparison and exit 2 indicates failures.
