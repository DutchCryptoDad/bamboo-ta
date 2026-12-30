"""Generate README categories and the full reference from the browser registry."""

import sys
import inspect
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not __package__ and (ROOT / "bamboo_ta").is_dir():
    sys.path.insert(0, str(ROOT))

from bamboo_ta.start_here import _indicator_catalog  # noqa: E402

BAMBOO_TA_DIR = ROOT / "bamboo_ta"
DOCS_DIR = ROOT / "documentation"
OUTPUT_FILE = DOCS_DIR / "indicators.md"
README_FILE = ROOT / "README.md"


def snake_to_title(name: str) -> str:
    """Convert snake_case to Title Case."""
    acronyms = set(
        "atr btc cci dpo ema hma imi ma macd mfi obv qqe rsi sar sma smi ssl td tos tr trix ttm vidya vwap vwma wma".split()
    )
    return " ".join(word.upper() if word in acronyms else word.title() for word in name.split("_"))


def collect_indicators_by_category():
    """Include aliases and functions that share a module."""
    return {
        category: [snake_to_title(n) for n in group]
        for category, group in _indicator_catalog().items()
    }


def update_readme_indicators(indicators_by_category):
    """Update the indicator section in README.md."""
    if not README_FILE.exists():
        print(f"Error: {README_FILE} does not exist.")
        return

    # Read the current README content
    with open(README_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # Find the indicator categories section boundaries
    start_line = None
    end_line = None

    for i, line in enumerate(lines):
        if line.strip() == "## Indicator Categories":
            start_line = i
        elif start_line is not None and line.strip() == "---":
            # Found the separator before Testing & Validation section
            end_line = i
            break

    if start_line is None:
        print("Error: Could not find '## Indicator Categories' section in README.md")
        return

    if end_line is None:
        print("Error: Could not find end of indicator categories section in README.md")
        return

    # Create the new indicator section
    new_section = []
    new_section.append("## Indicator Categories\n")
    new_section.append("\n")
    new_section.append(
        "Bamboo-TA includes a wide range of technical analysis indicators organized into the following categories:\n"
    )
    new_section.append("\n")

    # Category descriptions
    category_descriptions = {
        "analytics": "Statistical, cross-market and price structure calculations.",
        "pine_studies": "Numerical Pine studies evaluated on closed candles.",
        "candles": "Indicators for candlestick pattern analysis and transformations:",
        "cycles": "Indicators for analyzing market cycles:",
        "momentum": "Indicators that measure the rate of change in price movements:",
        "trend": "Indicators that help identify the direction of market trends:",
        "utility": "Utility functions and indicators for various calculations:",
        "volatility": "Indicators that measure the rate and magnitude of price changes:",
        "volume": "Indicators that incorporate trading volume to confirm price movements:",
    }

    for category, indicators in indicators_by_category.items():
        new_section.append(f"### {snake_to_title(category)}\n")
        new_section.append("\n")

        # Add category description
        if category in category_descriptions:
            new_section.append(f"{category_descriptions[category]}\n")
            new_section.append("\n")

        for indicator in indicators:
            new_section.append(f"- {indicator}\n")
        new_section.append("\n")

    # Replace the old section with the new one
    new_lines = lines[:start_line] + new_section + lines[end_line:]

    # Write the updated README
    with open(README_FILE, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    print("README.md indicator section updated")


def main():
    if not BAMBOO_TA_DIR.exists():
        print(f"Error: {BAMBOO_TA_DIR} does not exist.")
        sys.exit(1)
    DOCS_DIR.mkdir(exist_ok=True)

    # Collect indicators by category
    indicators_by_category = collect_indicators_by_category()

    # Generate documentation file
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        out.write("# Bamboo TA Indicators Documentation\n")
        for category, group in _indicator_catalog().items():
            out.write(f"\n# {snake_to_title(category)}\n")
            for name, function in group.items():
                out.write(f"\n## {snake_to_title(name)}\n\n")
                out.write(f"`bta.{name}` · `df.bta.{name}`\n\n")
                if name != function.__name__:
                    out.write(
                        f"Alias of `{function.__name__}`. Use either name in the following examples.\n\n"
                    )
                doc = inspect.getdoc(function)
                if not doc:
                    raise ValueError(f"Missing documentation for {name}")
                out.write(doc + "\n")
    print(f"Documentation written to {OUTPUT_FILE}")

    # Update README.md indicator section
    update_readme_indicators(indicators_by_category)


if __name__ == "__main__":
    main()
