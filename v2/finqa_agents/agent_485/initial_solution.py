import argparse
import re
import textwrap

SCENARIO_DESCRIPTION = textwrap.dedent("""
stock based compensation overview maa accounts for its stock based employee compensation plans in accordance with accounting standards governing stock based compensation .
these standards require an entity to measure the cost of employee services received in exchange for an award of an equity instrument based on the award's fair value on the grant date and recognize the cost over the period during which the employee is required to provide service in exchange for the award , which is generally the vesting period .
any liability awards issued are remeasured at each reporting period .
maa 2019s stock compensation plans consist of a number of incentives provided to attract and retain independent directors , executive officers and key employees .
incentives are currently granted under the second amended and restated 2013 stock incentive plan , or the stock plan , which was approved at the 2018 annual meeting of maa shareholders .
...
""")

# The table is part of the source text we would normally receive.
TABLE_TEXT = textwrap.dedent("""
||2018|2017|2016|
|-|-|-|-|
|risk free rate|1.61% ( 1.61 % ) - 2.14% ( 2.14 % )|0.65% ( 0.65 % ) - 1.57% ( 1.57 % )|0.49% ( 0.49 % ) - 1.27% ( 1.27 % )|
|dividend yield|3.884% ( 3.884 % )|3.573% ( 3.573 % )|3.634% ( 3.634 % )|
|volatility|15.05% ( 15.05 % ) - 17.18% ( 17.18 % )|20.43% ( 20.43 % ) - 21.85% ( 21.85 % )|18.41% ( 18.41 % ) - 19.45% ( 19.45 % )|
|requisite service period|3 years|3 years|3 years|
""")


def extract_risk_free_rate_2018(table_text: str) -> str:
    """Extract the 2018 risk-free rate range from the markdown table and
    return the average as a string with a percent sign appended.
    """
    # Find the row that starts with |risk free rate|
    pattern_row = re.compile(r"^\|\s*risk free rate\s*\|([^|]+)\|", re.IGNORECASE | re.MULTILINE)
    match_row = pattern_row.search(table_text)
    if not match_row:
        raise ValueError("Risk-free rate row not found in table text.")

    cell_2018 = match_row.group(1).strip()

    # Extract all numbers like 1.61 and 2.14 preceding a percent sign
    numbers = [float(n) for n in re.findall(r"(\d+\.\d+)\s*%", cell_2018)]
    if not numbers:
        raise ValueError("No numeric values found in 2018 risk-free rate cell.")

    # The first two numeric percentages correspond to the range endpoints
    # (could be identical if a single value is provided)
    if len(numbers) == 1:
        average = numbers[0]
    else:
        average = sum(numbers[:2]) / 2

    # Format to three decimal places when needed (here 1.875%)
    return f"{average:.3f}%".rstrip("0").rstrip(".") + "%"  # clean trailing zeros


def main():
    parser = argparse.ArgumentParser(description="Compute average 2018 risk-free rate from scenario table.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = extract_risk_free_rate_2018(TABLE_TEXT)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
