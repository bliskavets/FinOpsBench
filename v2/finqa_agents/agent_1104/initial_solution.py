import argparse
import re

# Full scenario text containing the markdown table
SCENARIO = """
economic useful life is the duration of time an asset is expected to be productively employed by us , which may be less than its physical life .
...
----
Table:

||decrease lifeby 1 year|increase life by 1 year|
|-|-|-|
|merchant gases|$ 32|$ -24 ( 24 )|
|electronics and performance materials|$ 12|$ -11 ( 11 )|
----
impairment of assets plant and equipment plant and equipment held for use is grouped for impairment testing at the lowest level for which there is identifiable cash flows .
... (rest of scenario) ...
"""

QUESTION = "considering the contract terms of 10 years , what will be the total expense with the depreciation of the electronics and performance materials segment?"

###############################################################################
# Helper functions
###############################################################################

def _extract_table_text(raw: str) -> str:
    """Return the substring that corresponds to the markdown table.

    The table is delimited by two lines consisting solely of four hyphens ("----").
    """
    # split keeps empty strings around the delimiters, so the table is the piece
    # sandwiched between the first and second occurrence of "----".
    parts = raw.split("----")
    if len(parts) < 3:
        raise ValueError("Could not locate table delimiters in scenario text")
    # parts[0] – text before 1st delimiter
    # parts[1] – *table plus heading* (between delimiters)
    # parts[2] – text after 2nd delimiter
    return parts[1]  # return block containing the table and its heading


def _get_electronics_row(table_text: str) -> str:
    """Extract the line in the markdown table corresponding to the electronics segment."""
    for line in table_text.splitlines():
        if "electronics and performance materials" in line.lower():
            return line
    raise ValueError("Electronics and performance materials row not found in table")


def _parse_annual_depreciation(row: str) -> int:
    """Given the row string, return the annual depreciation expense (absolute value).

    The annual amount is the integer enclosed in parentheses in the *increase life
    by 1 year* column, e.g. "$ -11 ( 11 )" -> 11.
    """
    match = re.search(r"\(\s*(-?\d+)\s*\)", row)
    if not match:
        raise ValueError("Could not find a value inside parentheses in the row")
    return abs(int(match.group(1)))  # ensure positive value


def compute_total_depreciation(contract_term_years: int) -> int:
    """Compute the total depreciation expense for the contract term (in millions)."""
    table_text = _extract_table_text(SCENARIO)
    electronics_row = _get_electronics_row(table_text)
    annual_dep = _parse_annual_depreciation(electronics_row)
    return annual_dep * contract_term_years

###############################################################################
# CLI
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute depreciation expense for the electronics segment.")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    contract_term = 10  # as stated in the question
    answer = compute_total_depreciation(contract_term)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()