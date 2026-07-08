"""Initial solution for computing balance change from 2013 to 2015.
The script parses the hard-coded table extracted from the scenario description,
computes the difference between the 2013 and 2015 balances (in thousands) and
writes the human-readable answer into the file specified by --output.
"""

import argparse
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Original table as it appears in the scenario description (kept verbatim).
TABLE_RAW = (
    "|balance at may 31 2013|$ -28464 ( 28464 )|\n"
    "|-|-|\n"
    "|utilization of foreign net operating loss carryforwards|2822|\n"
    "|allowance for foreign tax credit carryforward|18061|\n"
    "|other|382|\n"
    "|balance at may 31 2014|-7199 ( 7199 )|\n"
    "|utilization of foreign net operating loss carryforwards|3387|\n"
    "|other|-11 ( 11 )|\n"
    "|balance at may 31 2015|$ -3823 ( 3823 )|"
)

# ---------------------------------------------------------------------------
# Utility functions

BALANCE_ROW_RE = re.compile(r"balance at may 31 (\d{4})\|([^|]+)")
NUMBER_RE = re.compile(r"-?\d+")

def extract_balances(table_raw: str):
    """Return a dict {year: balance_int}. Balance is in thousands (already)."""
    balances = {}
    for line in table_raw.splitlines():
        m = BALANCE_ROW_RE.search(line.lower())
        if not m:
            continue
        year = int(m.group(1))
        # Take the first signed integer on that part of the line
        number_match = NUMBER_RE.search(m.group(2))
        if number_match:
            balances[year] = int(number_match.group())
    return balances


def compute_change(balances, start_year, end_year):
    start = balances[start_year]
    end = balances[end_year]
    change = end - start
    return change


def format_answer(change):
    direction = "increased" if change > 0 else "decreased"
    return f"{direction} $ {abs(change)} thousand"

# ---------------------------------------------------------------------------
# Main routine

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write answer to")
    args = parser.parse_args()

    balances = extract_balances(TABLE_RAW)
    # We only need 2013 and 2015 according to the question
    change = compute_change(balances, 2013, 2015)
    answer = format_answer(change)

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
