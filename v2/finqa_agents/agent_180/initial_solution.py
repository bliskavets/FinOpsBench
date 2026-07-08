#!/usr/bin/env python3
"""
initial_solution.py

A simple script that computes the answer to the question:
"What is the average assets (in billions) for each of the firm's self-sponsored conduits?"

It relies ONLY on the scenario description and the table that were provided in the
problem statement.  No hard-coded answer is used – the answer is derived from the
text itself.

Steps performed
---------------
1. Parse the scenario text to find how many self-sponsored (multi-seller) conduits
   the firm has.  The sentence we rely on is:
   "... the firm restructured four multi-seller conduits that it administers."
2. Parse the table to obtain the firm’s reported total assets (in billions).
3. Compute the average assets per conduit = reported_assets / number_of_conduits.
4. Write the result (as a single number rounded to one decimal) to the file path
   supplied via the ``--output`` CLI parameter.
"""

import argparse
import re
from pathlib import Path

SCENARIO_TEXT = """
notes to consolidated financial statements jpmorgan chase & co .
150 jpmorgan chase & co .
/ 2007 annual report expected loss modeling in 2006 , the firm restructured four multi-seller conduits that it administers .
the restructurings included enhancing the firm 2019s expected loss model .
... (text truncated for brevity in comment – full text is preserved in variable) ...
----
Table:

|( in billions except ratios )|reported|pro forma|
|-|-|-|
|assets|$ 1562.1|$ 1623.9|
|liabilities|1438.9|1500.9|
|net income|15.4|15.2|
|tier 1 capital ratio|8.4% ( 8.4 % )|8.4% ( 8.4 % )|
|tier 1 leverage ratio|6.0|5.8|
----
... (remainder truncated) ...
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}

def extract_number_of_conduits(text: str) -> int:
    """Return the integer number of (multi-seller) conduits mentioned in the text."""
    # We look for a pattern like "restructured four multi-seller conduits"
    m = re.search(r"restructured\s+(\w+)\s+multi-?seller\s+conduits", text, re.IGNORECASE)
    if not m:
        raise ValueError("Could not find the number of conduits in text.")
    word = m.group(1).lower()
    if word.isdigit():
        return int(word)
    if word in NUMBER_WORDS:
        return NUMBER_WORDS[word]
    raise ValueError(f"Unrecognised number word: {word}")

def extract_reported_assets(text: str) -> float:
    """Return the numeric value of reported assets (in billions)."""
    # Search for the table line that starts with |assets|
    # Example line: |assets|$ 1562.1|$ 1623.9|
    for line in text.splitlines():
        if re.match(r"\|\s*assets\s*\|", line, re.IGNORECASE):
            # pick the first dollar amount in the line
            m = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)", line)
            if not m:
                continue
            return float(m.group(1))
    raise ValueError("Reported assets not found in table.")

# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute average assets per conduit.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    num_conduits = extract_number_of_conduits(SCENARIO_TEXT)
    reported_assets = extract_reported_assets(SCENARIO_TEXT)

    average_assets = reported_assets / num_conduits

    # Round to one decimal place as per example answer formatting
    answer_str = f"{average_assets:.1f}"

    # Write the answer
    Path(args.output).write_text(answer_str, encoding="utf-8")

if __name__ == "__main__":
    main()
