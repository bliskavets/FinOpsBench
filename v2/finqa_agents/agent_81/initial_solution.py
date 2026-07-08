import argparse, re, json, pathlib, sys, textwrap

def extract_balance(text: str, balance_label: str) -> int:
    """Extract an integer balance following the provided label from the table text."""
    # Build a regex that searches for the label (case-insensitive, spaces become ' +' to be lenient)
    # then captures everything up to the next non-digit / non-comma / non-dollar / non-parenthesis sequence.
    pattern = re.compile(
        rf"{re.escape(balance_label)}\s*\|\s*\$?\s*([0-9,]+)",
        re.IGNORECASE,
    )
    m = pattern.search(text)
    if not m:
        raise ValueError(f"Could not locate balance for label: {balance_label}")
    # Remove commas and convert to int
    return int(m.group(1).replace(",", ""))


def compute_percentage_change(start_val: int, end_val: int) -> float:
    """Return percentage change from start_val to end_val (negative if decrease)."""
    return (end_val - start_val) / start_val * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format the percentage with the specified decimals, keeping the sign and appending %."""
    rounded = round(value, decimals)
    # Ensure we always show sign for negative but not for positive
    return f"{rounded}%" if rounded < 0 else f"+{rounded}%"


def main(raw_output_path: str):
    # Scenario text containing the table exactly as provided.
    scenario = textwrap.dedent(
        """
        the following table summarizes the changes in the company 2019s valuation allowance: .
        ----
        Table:

        |balance at january 1 2010|$ 25621|
        |-|-|
        |increases in current period tax positions|907|
        |decreases in current period tax positions|-2740 ( 2740 )|
        |balance at december 31 2010|$ 23788|
        |increases in current period tax positions|1525|
        |decreases in current period tax positions|-3734 ( 3734 )|
        |balance at december 31 2011|$ 21579|
        |increases in current period tax positions|0|
        |decreases in current period tax positions|-2059 ( 2059 )|
        |balance at december 31 2012|$ 19520|
        ----
        """
    )

    # Extract the required balances
    start_balance = extract_balance(scenario, "balance at january 1 2010")
    end_balance = extract_balance(scenario, "balance at december 31 2012")

    pct_change = compute_percentage_change(start_balance, end_balance)
    answer = format_percentage(pct_change, 1)

    # Write the answer to the provided output path
    pathlib.Path(raw_output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to store the answer")
    args = parser.parse_args()

    main(args.output)
