---
trigger: always_on
---

# Build New Bamboo-TA Indicator
1. **Define Spec:** Identify category (momentum, trend, etc.) and required inputs.
2. **Implement Contract:** - Apply `verify_series`.
   - Use `bamboo_ta.utils` helpers (EMA, SMA, RMA).
   - Apply `finalize_dataframe` or `apply_offset_and_fill`.
3. **Docstring:** Follow the `frama_channel` style exactly. Include "Key Features" and "Interpretation."
4. **Test Hook:** Add the `test()` function and `if __name__ == "__main__": test()` guard.
5. **Registration:** Remind the user to update the category `__init__.py`.