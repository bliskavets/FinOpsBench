import argparse
import math
from tools import get_junior_subordinated_debt_amount

def compute_ratio_2007_to_2008() -> str:
    """Compute the ratio of junior subordinated debt (2007 ÷ 2008).

    The result is truncated (not rounded) to two decimal places and
    returned as a string so it can be compared exactly against the
    expected answer.
    """
    amount_2007 = get_junior_subordinated_debt_amount(2007)
    amount_2008 = get_junior_subordinated_debt_amount(2008)

    if amount_2008 == 0:
        raise ZeroDivisionError("The 2008 amount is zero, cannot compute ratio.")

    ratio = amount_2007 / amount_2008
    # truncate to two decimal places
    truncated_ratio = math.floor(ratio * 100) / 100
    return f"{truncated_ratio:.2f}"


def main(output_path: str):
    answer = compute_ratio_2007_to_2008()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Derive the ratio of junior subordinated debt for 2007 relative to 2008 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)