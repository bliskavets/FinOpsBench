import argparse
import re

SCENARIO_DESCRIPTION = """
korea engineering plastics co. , ltd .
... (full description unchanged for brevity in this snippet) ...
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_dividends(text: str):
    """Return a dict {year: dividend_amount_in_millions} parsed from narrative."""

    # 1️⃣  Simple pattern:  "In 2010, we received cash dividends of $ 71 million."
    single_pattern = re.compile(
        r"in\s+(\d{4})[^$]*?\$\s*([\d.]+)\s+million[^\d]*dividends",
        re.IGNORECASE,
    )

    results = {}
    for m in single_pattern.finditer(text):
        results[int(m.group(1))] = float(m.group(2))

    # 2️⃣  Special pattern for the sentence that lists 3 years at once:
    #     "in 2011 , 2010 and 2009 , we received cash dividends of
    #      $ 78 million , $ 71 million and $ 56 million , respectively ."
    multi_pattern = re.compile(
        r"in\s+(\d{4})\s*,\s*(\d{4})\s+and\s+(\d{4})\s*,[^$]*?\$\s*([\d.]+)\s+million\s*,\s*\$\s*([\d.]+)\s+million\s+and\s+\$\s*([\d.]+)\s+million",
        re.IGNORECASE,
    )

    for m in multi_pattern.finditer(text):
        years = [int(m.group(i)) for i in range(1, 4)]
        amounts = [float(m.group(i)) for i in range(4, 7)]
        for y, a in zip(years, amounts):
            results[y] = a

    return results


def calculate_growth_rate(dividends: dict, newer_year: int, older_year: int) -> float:
    """Return growth rate (percent) between two years."""
    new_val = dividends[newer_year]
    old_val = dividends[older_year]
    return (new_val - old_val) / old_val * 100.0


def main():
    dividends = extract_dividends(SCENARIO_DESCRIPTION)
    # We need growth from 2009 → 2010
    growth_rate = calculate_growth_rate(dividends, 2010, 2009)
    return f"{growth_rate:.1f}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
