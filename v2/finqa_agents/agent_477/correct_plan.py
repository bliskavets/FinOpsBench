import argparse
from decimal import Decimal, ROUND_HALF_UP
import tools

def compute_q4_share_percent(year: int) -> str:
    # 1. Get total shares for the whole year
    total_year_shares = tools.get_total_shares_repurchased_for_year(year)

    # 2. Collect the Q4 months from helper tool and sum their shares
    q4_months = tools.list_q4_months()
    q4_shares = sum(
        tools.get_monthly_share_repurchase(year, m) for m in q4_months
    )

    # 3. Compute percentage (use Decimal for correct rounding to single decimal)
    percent = (Decimal(q4_shares) / Decimal(total_year_shares)) * Decimal(100)
    percent_rounded = percent.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

    return f"{percent_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_q4_share_percent(2018)

    with open(args.output, "w") as f:
        f.write(answer)

    # Optional stdout for quick inspection
    print(answer)


if __name__ == "__main__":
    main()