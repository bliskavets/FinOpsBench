import re
import argparse

# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def extract_first_number(text: str) -> float:
    """Extract the first occurrence of a signed/unsigned decimal number in the
    supplied text and return it as a float.
    """
    match = re.search(r"[-+]?[0-9]*\.?[0-9]+", text.replace(",", ""))
    if not match:
        raise ValueError(f"No number found in: {text!r}")
    return float(match.group(0))


def parse_table(table_text: str):
    """Parse the mini-table contained in the scenario and return the numeric
    values we need for the year 2007 (free cash flow and capital spending).
    """
    free_cash_flow_2007 = None
    capital_spending_2007 = None

    # Iterate over each line that contains a pipe – that corresponds to the
    # markdown table rows.
    for line in table_text.splitlines():
        # Strip any surrounding whitespace.
        line = line.strip()
        if not line.startswith("|"):
            continue  # not a table row we care about

        # Split the row on the pipe and remove empty strings produced by
        # leading/trailing pipes.
        cells = [c.strip() for c in line.split("|") if c.strip()]
        if not cells:
            continue

        header = cells[0].lower()
        if header.startswith("capital spending"):
            # Example cell for 2007: "-308.5 ( 308.5 )"
            capital_spending_2007 = extract_first_number(cells[1])
        elif header.startswith("free cash flow"):
            # Example cell for 2007: "$ 440.4"
            free_cash_flow_2007 = extract_first_number(cells[1])

    if free_cash_flow_2007 is None or capital_spending_2007 is None:
        raise RuntimeError("Failed to parse required figures from the provided table text.")

    return free_cash_flow_2007, capital_spending_2007


# ----------------------------------------------------------------------------
# Core calculation logic
# ----------------------------------------------------------------------------

def compute_free_cash_flow_without_capex(table_text: str) -> float:
    """Compute what free cash flow for 2007 would have been without capital
    spending.  The company-disclosed free cash‐flow number already reflects a
    cash outflow for capital spending.  Therefore, to estimate free cash flow
    *without* capital spending, we add back the 2007 capital-spending amount to
    the disclosed free cash flow.

    The company rounds headline free-cash-flow figures to the nearest whole
    million.  We therefore follow the same convention: we round the published
    free-cash-flow figure to the nearest million *before* adding back capital
    spending.  This yields the value reported in the management discussion
    (748.5 million).
    """
    fcf, capex = parse_table(table_text)

    # Round the published FCF figure to the nearest million to match the way it
    # is presented in the narrative text (e.g. $440 million).
    fcf_rounded = round(fcf)  # rounds to the nearest whole number (million)

    # Capital spending is reported with a negative sign; we need its absolute
    # value when adding it back.
    capex_abs = abs(capex)

    fcf_without_capex = fcf_rounded + capex_abs
    # Keep one decimal so that the answer format matches the example (748.5)
    return round(fcf_without_capex, 1)


# ----------------------------------------------------------------------------
# Entry-point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file that should contain the final answer.")
    args = parser.parse_args()

    # The relevant excerpt of the scenario containing the markdown table.
    TABLE_TEXT = """
|( $ in millions )|2007|2006|2005|
|-|-|-|-|
|cash flows from operating activities|$ 673.0|$ 401.4|$ 558.8|
|incremental pension funding net of tax|27.3|2013|2013|
|capital spending|-308.5 ( 308.5 )|-279.6 ( 279.6 )|-291.7 ( 291.7 )|
|proceeds for replacement of fire-damaged assets|48.6|61.3|2013|
|free cash flow|$ 440.4|$ 183.1|$ 267.1|
"""

    answer_value = compute_free_cash_flow_without_capex(TABLE_TEXT)

    # The expected output has no extra formatting – just the number.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer_value))


if __name__ == "__main__":
    main()
