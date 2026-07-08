import argparse
import re

SCENARIO_TEXT = """
|( dollars in millions )|2018|2017|
|sales return rebate and discount liabilities beginning of year|$ 4172.0|$ 3601.8|
|reduction of net sales due to sales returns discounts and rebates ( 1 )|12529.6|10603.4|
|cash payments of discounts and rebates|-12023.4 ( 12023.4 )|-10033.2 ( 10033.2 )|
|sales return rebate and discount liabilities end of year|$ 4678.2|$ 4172.0|
"""


def extract_liability_values(table_text: str):
    """Extract 2018 and 2017 end-of-year liability values from the markdown table."""
    # Find the row that contains the phrase we're interested in
    pattern = (r"\|\s*sales return rebate and discount liabilities end of year\s*\|"  # row header
               r"\$?\s*([0-9.,-]+)\s*\|"  # 2018 value (group 1)
               r"\$?\s*([0-9.,-]+)\s*\|")  # 2017 value (group 2)
    match = re.search(pattern, table_text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not locate the required row in the table text.")

    def _clean(num_str):
        return float(num_str.replace(',', '').replace('(', '').replace(')', '').strip())

    value_2018 = _clean(match.group(1))
    value_2017 = _clean(match.group(2))
    return value_2018, value_2017


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Return the percentage change between two values."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change of liability balances.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    val_2018, val_2017 = extract_liability_values(SCENARIO_TEXT)
    pct_change = calculate_percentage_change(val_2018, val_2017)

    # Round to nearest whole percent as in expected answer (12%)
    pct_change_rounded = round(pct_change)
    answer = f"{pct_change_rounded}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
