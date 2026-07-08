import argparse
from tools import get_total_amount_for_obligation


def compute_percentage(part: float, whole: float) -> str:
    """Return percentage as a whole-number string with a percent sign."""
    if whole == 0:
        raise ZeroDivisionError("Total amount cannot be zero when computing percentage.")
    pct = round((part / whole) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of total contractual obligations attributable to lease obligations.")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    # 1. Retrieve needed amounts via high-level DB tools
    lease_total = get_total_amount_for_obligation("lease obligations")
    overall_total = get_total_amount_for_obligation("total")

    # 2. Calculate percentage and write result
    answer = compute_percentage(lease_total, overall_total)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
