import argparse
import re

# -----------------------------------------------------------------------------
# Scenario text (truncated at the environmental-costs section just to keep the
# context available for the parser; the whole text is *not* required for the
# calculation but we keep enough so that the table is present).
# -----------------------------------------------------------------------------
SCENARIO_TEXT = """
investment tax credits have been deferred by the regulated utility subsidiaries and are being amortized to income over the average estimated service lives of the related assets .
the company recognizes accrued interest and penalties related to tax positions as a component of income tax expense and accounts for sales tax collected from customers and remitted to taxing authorities on a net basis .
see note 14 2014income taxes for additional information .
allowance for funds used during construction afudc is a non-cash credit to income with a corresponding charge to utility plant that represents the cost of borrowed funds or a return on equity funds devoted to plant under construction .
the regulated utility subsidiaries record afudc to the extent permitted by the pucs .
the portion of afudc attributable to borrowed funds is shown as a reduction of interest , net on the consolidated statements of operations .
any portion of afudc attributable to equity funds would be included in other , net on the consolidated statements of operations .
afudc is provided in the following table for the years ended december 31: .

----
Table:

||2018|2017|2016|
|-|-|-|-|
|allowance for other funds used during construction|$ 24|$ 19|$ 15|
|allowance for borrowed funds used during construction|13|8|6|
----
"""

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def extract_allowance_values(text: str):
    """Parse *inline markdown table* and return the 2018 values for
    *allowance for other funds used during construction* ("other") and
    *allowance for borrowed funds used during construction* ("borrowed").

    The parser is purposely generic enough to survive layout noise:
    1. It scans only lines that start with a vertical bar (‗|‗).
    2. It skips header / separator rows where the 2018-cell has *no digits*.
    """

    other_val: float | None = None
    borrowed_val: float | None = None

    for line in text.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # not a table row

        # Split, keep inner cells trimmed.
        cells = [c.strip() for c in line.split('|')]
        if len(cells) < 4:
            continue  # not enough columns

        row_label = cells[1].lower()
        cell_2018 = cells[2]

        # Ignore rows where the 2018 cell has no digits (these are header / sep)
        if not re.search(r'\d', cell_2018):
            continue

        # Remove everything except digits, dot and minus sign.
        numeric_part = re.sub(r'[^0-9.\-]', '', cell_2018)
        if numeric_part in ('', '-', '.'):  # still not a valid number
            continue

        value = float(numeric_part)

        if 'other funds' in row_label:
            other_val = value
        elif 'borrowed funds' in row_label:
            borrowed_val = value

    if other_val is None or borrowed_val is None:
        raise ValueError('Failed to extract both allowance values from scenario.')

    return other_val, borrowed_val


def compute_percentage(other: float, borrowed: float) -> str:
    """Return borrowed as a percentage of other, with one decimal place."""
    percentage = borrowed / other * 100
    return f"{percentage:.1f}%"


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Calculate 2018 borrowed allowance as % of other allowance.")
    parser.add_argument('--output', required=True, help='File to write the final answer.')
    args = parser.parse_args()

    other_2018, borrowed_2018 = extract_allowance_values(SCENARIO_TEXT)
    answer = compute_percentage(other_2018, borrowed_2018)

    with open(args.output, 'w') as fp:
        fp.write(answer)


if __name__ == '__main__':
    main()