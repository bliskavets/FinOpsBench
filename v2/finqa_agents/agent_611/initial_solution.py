import argparse
import re


def parse_table(table_str: str) -> dict:
    """Parse a markdown-style table and return a mapping of period -> amount.

    Any row that does not contain a numeric amount is skipped.  In particular,
    the row with dashes ("|-|-|") caused the previous crash because the string
    "-" cannot be converted to *float*.  We now explicitly verify that the
    cleaned amount contains at least one digit before casting it to *float*.
    """

    amounts = {}

    for line in table_str.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue  # ignore non-table lines

        # Remove the leading and trailing pipe, then split on the remaining
        # pipes.  Filter out empty strings that come from consecutive pipes or
        # whitespace.
        parts = [p.strip() for p in line.strip("|").split("|") if p.strip()]
        if len(parts) != 2:
            continue  # header row or malformed row

        period, amount_raw = parts

        # Strip everything except digits, the decimal point and a leading minus.
        amount_clean = re.sub(r"[^0-9.\-]", "", amount_raw)

        # Skip rows whose *amount* field does not actually contain digits
        # (e.g., the header-separator row "|-|-|").
        if not re.search(r"[0-9]", amount_clean):
            continue

        amount_value = float(amount_clean)
        amounts[period.lower()] = amount_value

    return amounts


def calculate_percentage(amounts: dict, period_key: str) -> str:
    """Return the share (as a percentage string) of *period_key* vs *total*."""

    period_key = period_key.lower()
    if period_key not in amounts or "total" not in amounts:
        raise KeyError("Required keys are missing in the parsed amounts.")

    period_amount = amounts[period_key]
    total_amount = amounts["total"]

    if total_amount == 0:
        raise ZeroDivisionError("Total amount is zero; cannot compute percentage.")

    percentage = (period_amount / total_amount) * 100

    # The expected answer is an integer percentage (e.g., "15%"), so we round
    # to the nearest whole number.
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of future minimum rental payments due in 2018.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # The markdown-style table extracted from the 10-K filing.
    # ------------------------------------------------------------------
    table_markdown = """
|$ in millions|as of december 2016|
|-|-|
|2017|$ 290|
|2018|282|
|2019|238|
|2020|206|
|2021|159|
|2022 - thereafter|766|
|total|$ 1941|
"""

    amounts = parse_table(table_markdown)
    answer = calculate_percentage(amounts, "2018")

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
