import argparse
from tools import fetch_purchase_commitment


def compute_percentage(year: str = "2016", total_key: str = "total") -> str:
    """Compute the percentage of commitments for *year* over *total_key*.

    Returns the percentage rounded to the nearest integer followed by a
    percent sign, e.g. "31%".
    """
    year_value = fetch_purchase_commitment(year)
    total_value = fetch_purchase_commitment(total_key)
    if total_value == 0:
        raise ZeroDivisionError("Total commitments amount is zero – cannot compute percentage.")

    percentage = round(year_value / total_value * 100)
    return f"{int(percentage)}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan for purchase commitment percentage question")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()