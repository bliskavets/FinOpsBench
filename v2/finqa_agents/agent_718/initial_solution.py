import argparse, re, math, textwrap

def extract_intangible_value(table_text: str) -> float:
    """
    Extract the intangible assets value (given in thousands) from the markdown like table text.
    Returns the value as a float (in thousands).
    """
    # Find the line that contains 'intangible assets'
    pattern = re.compile(r"intangible assets.*?\|\s*([\d,]+)", re.IGNORECASE)
    match = pattern.search(table_text)
    if not match:
        raise ValueError("Could not locate intangible assets value in the table text.")
    # Remove commas and convert to int
    value_thousands = int(match.group(1).replace(',', ''))
    return value_thousands


def compute_annual_amortization(intangible_thousands: float, useful_life_years: int = 20) -> float:
    """
    intangible_thousands : value in thousands of dollars
    useful_life_years   : amortization period (default 20 years)

    Returns the annual amortization expense in millions, truncated (floor) to a single decimal place.
    """
    intangible_millions = intangible_thousands / 1000.0  # convert thousands -> millions
    annual = intangible_millions / useful_life_years
    # Truncate to one decimal place (flooring) as the company would usually present approximate numbers
    annual_truncated = math.floor(annual * 10) / 10.0
    return annual_truncated


def build_table_string() -> str:
    """Returns the table string exactly as it appears in the scenario description."""
    return textwrap.dedent(
        """
        ||preliminary purchase price allocation|
        |-|-|
        |non-current assets|$ 24460|
        |property and equipment|138959|
        |intangible assets ( 1 )|117990|
        |other non-current liabilities|-18195 ( 18195 )|
        |fair value of net assets acquired|$ 263214|
        |goodwill ( 2 )|47481|
        """
    )


def main(output_path: str):
    table_text = build_table_string()
    intangible_value_thousands = extract_intangible_value(table_text)
    annual_expense_millions = compute_annual_amortization(intangible_value_thousands)
    # Format as one decimal without trailing zeros beyond the single decimal place
    answer_str = f"{annual_expense_millions:.1f}"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the annual amortization expense for the given scenario and write the answer.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)