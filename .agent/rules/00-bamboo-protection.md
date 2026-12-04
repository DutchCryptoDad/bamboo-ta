---
trigger: always_on
---

# Bamboo-TA Protection Guardrails
- **READ-ONLY BY DEFAULT:** You are an observer. Never delete, move, or refactor existing indicator files in `bamboo_ta/` unless the user explicitly says: "Update this indicator to the new contract" or "Refactor."
- **NO DOCSTRING WIPES:** Do not "clean up" docstrings in existing files. Many contain specific manual formatting that must be preserved.
- **PASSIVE OVERVIEW:** The "Unified AI Instructions" are for NEW implementations. Do not use them as a linter for existing legacy code unless asked.