"""initial_solution.py

This script calculates the percentage change in Tier 1 capital between 2012 and 2013
from the scenario description that contains an ASCII table.

It must be runnable as:
    python initial_solution.py --output answer.txt
and will write the final answer (a string, e.g. "8%") to the file provided with
--output.
"""

import argparse
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Raw scenario text (excerpt).
# We embed it here exactly as supplied so that the script can parse the values
# instead of hard-coding the final answer.
# ---------------------------------------------------------------------------
SCENARIO_TEXT = """
notes to consolidated financial statements the table below presents information regarding group inc . 2019s regulatory capital ratios and tier 1 leverage ratio under basel i , as implemented by the federal reserve board .
the information as of december 2013 reflects the revised market risk regulatory capital requirements .
these changes resulted in increased regulatory capital requirements for market risk .
the information as of december 2012 is prior to the implementation of these revised market risk regulatory capital requirements. .

----
Table:

|$ in millions|as of december 2013|as of december 2012|
|-|-|-|
|tier 1 capital|$ 72471|$ 66977|
|tier 2 capital|$ 13632|$ 13429|
|total capital|$ 86103|$ 80406|
|risk-weighted assets|$ 433226|$ 399928|
|tier 1 capital ratio|16.7% ( 16.7 % )|16.7% ( 16.7 % )|
|total capital ratio|19.9% ( 19.9 % )|20.1% ( 20.1 % )|
|tier 1 leverage ratio|8.1% ( 8.1 % )|7.3% ( 7.3 % )|
----
"""


def extract_tier1_capital_values(text: str):
    """Return Tier 1 capital values for 2013 and 2012 as integers.

    The function searches the markdown-like table for the row that starts with
    "tier 1 capital" (case-insensitive) and then extracts the two numeric
    columns that correspond to 2013 and 2012, stripping any $ signs, commas,
    and whitespace.
    """
    tier1_pattern = re.compile(r"^\|\s*tier 1 capital\s*\|([^|]+)\|([^|]+)\|", re.IGNORECASE | re.MULTILINE)
    match = tier1_pattern.search(text)
    if not match:
        raise ValueError("Tier 1 capital row not found in the provided text.")

    def clean_number(cell: str) -> int:
        """Remove $ signs, commas, parentheses, and whitespace, then cast to int."""
        cleaned = re.sub(r"[^0-9]", "", cell)
        if cleaned == "":
            raise ValueError(f"Unable to parse numeric value from cell: {cell}")
        return int(cleaned)

    value_2013 = clean_number(match.group(1))
    value_2012 = clean_number(match.group(2))
    return value_2013, value_2012


def compute_percentage_change(old: int, new: int) -> float:
    """Compute the percentage change from old → new."""
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in Tier 1 capital between 2012 and 2013.")
    parser.add_argument("--output", required=True, help="Path to file where the result will be written.")
    args = parser.parse_args()

    tier1_2013, tier1_2012 = extract_tier1_capital_values(SCENARIO_TEXT)
    pct_change = compute_percentage_change(tier1_2012, tier1_2013)

    # As per expected answer, we round to the nearest whole percent.
    answer_str = f"{round(pct_change)}%"

    # Write the result
    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
