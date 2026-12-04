---
trigger: always_on
---

# Pandas Safety & Error Prevention
- **Shifted Boolean Trap:** When using `.shift()` on boolean Series, you MUST use `.fillna(False)` before applying logical operators like `~` to avoid `TypeError`.
- **Type Conversion:** Avoid direct `.fillna()` on object dtypes; use explicit type conversion first.
- **Vectorization:** Prefer vectorized operations. Only use loops if the recurrence calculation requires the previous row's output.