# IndicatorPipeline acceptance checks

- **5.1** Reproduce RSI(14) followed by SMA(10) of `RSI_14` with two workers.
  Schedule independent nodes concurrently and wait for dependencies. Require
  deterministic ordering, identical sequential values and consistent error logs.
  Test cycles, missing inputs, duplicate outputs, worker exceptions, timeouts,
  notebooks, macOS and Linux. Record any platforms left untested.
- **5.2** Run RSI(7) and RSI(14) together. Specify aliases, duplicate alias
  rejection, stable retrieval, ambiguous legacy lookup and reset on rerun.
  Verify both raw results and appended columns.
- **5.3** Measure peak parent and worker memory, bytes serialized and runtime
  on identical inputs. Compare full copies with required-column views, immutable
  arrays, batching, caching and shared memory. Include startup overhead and
  cleanup on failure. Adopt changes only after equivalence and measurable gains.
