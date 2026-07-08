import argparse
from tools_augmented import get_annual_revenue, get_annual_total_revenue


SEGMENT_NAME = "Investing & Lending"
YEAR = 2013
CATEGORY_NAME = "equity securities"


def compute_equity_share_in_investing_lending_2013() -> str:
    """Return the percentage of total I&L net revenues coming from equity securities in 2013."""
    equity_rev = get_annual_revenue(SEGMENT_NAME, YEAR, CATEGORY_NAME)
    total_rev = get_annual_total_revenue(SEGMENT_NAME, YEAR)

    if equity_rev is None or total_rev in (None, 0):
        raise ValueError("Required data missing from database; ensure synthetic DB has been generated.")

    pct = round((equity_rev / total_rev) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute correct answer using augmented tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = compute_equity_share_in_investing_lending_2013()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
