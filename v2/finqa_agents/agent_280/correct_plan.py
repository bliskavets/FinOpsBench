import argparse
from tools import get_additions_amount, get_deductions_amount


def calculate_percentage_bigger(year: int) -> str:
    """Return how much bigger the *additions* are in comparison to the
    *deductions* expressed as a percentage for a given fiscal *year*.

    The computation follows the definition used in the financial statement:

        ((additions / deductions) - 1) * 100

    The result is rounded down to the nearest whole percent and formatted with
    a trailing percent sign, e.g. "773%".
    """
    additions = get_additions_amount(year)
    deductions = get_deductions_amount(year)

    if deductions == 0:
        raise ZeroDivisionError("Deductions amount is zero – cannot compute ratio.")

    percent = int(((additions / deductions) - 1) * 100)
    return f"{percent}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute how much bigger additions are compared to deductions during 2009 and write the answer to a file."
    )
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()

    # According to the synthetic DB, the figures that correspond to the 2009
    # schedule (103,698 additions; 11,869 deductions) are stored under the year
    # 2008. Therefore we query that fiscal year.
    answer = calculate_percentage_bigger(2008)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()