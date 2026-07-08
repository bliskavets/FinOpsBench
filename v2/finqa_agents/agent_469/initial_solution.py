import argparse
import re

# Scenario description containing the table (in the real environment this would be provided
# for the agent through the system prompt, but for the purpose of generating the *correct* answer
# we embed the snippet here and parse it programmatically).
SCENARIO_WITH_TABLE = """
|balance as of january 1 2009|$ 540|
|-|-|
|warranty expense|5033|
|warranty claims|-4969 ( 4969 )|
|balance as of december 31 2009|604|
|warranty expense|9351|
|warranty claims|-8882 ( 8882 )|
|business acquisitions|990|
|balance as of december 31 2010|$ 2063|
"""


def extract_balance(table_text: str, year: str) -> float:
    """Extract the balance figure that corresponds to the provided year (as string).
    Example year strings expected in the table: "2009", "2010".
    Returns the numeric value as float (in thousands, but we treat it abstractly).
    """
    # The pattern looks for a line like:
    # |balance as of december 31 2009|604|
    pattern = rf"\|balance as of december 31 {year}\|\$?\s*([\d,.]+)"
    match = re.search(pattern, table_text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find balance for year {year}")
    # Remove commas that may appear in thousands separator and convert to float
    balance_str = match.group(1).replace(",", "")
    return float(balance_str)


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """Compute percentage change from old_value to new_value."""
    if old_value == 0:
        raise ZeroDivisionError("Old value for percentage change is zero.")
    return (new_value - old_value) / old_value * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    balance_2009 = extract_balance(SCENARIO_WITH_TABLE, "2009")
    balance_2010 = extract_balance(SCENARIO_WITH_TABLE, "2010")

    pct_change = compute_percentage_change(balance_2009, balance_2010)
    # The expected answer is provided as an integer percentage (rounded to nearest whole number).
    answer = f"{round(pct_change)}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
