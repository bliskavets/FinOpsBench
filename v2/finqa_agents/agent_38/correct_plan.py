import argparse
from tools import get_yearly_repurchase_total, get_monthly_repurchase_shares


def compute_q4_percentage(year: int) -> str:
    """Compute the percentage of yearly share repurchases that were executed in Q4.

    The function pulls the yearly total from the database and sums the shares
    for October (10), November (11) and December (12).
    """
    yearly_total = get_yearly_repurchase_total(year)

    # Q4 months: Oct (10), Nov (11), Dec (12)
    q4_months = [10, 11, 12]
    q4_total = sum(get_monthly_repurchase_shares(year, m) for m in q4_months)

    percentage = round(q4_total / yearly_total * 100, 1)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute Q4 share-repurchase percentage and write it to a file")
    parser.add_argument("--output", required=True, help="Path of the file where the result will be stored")
    args = parser.parse_args()

    answer = compute_q4_percentage(2014)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
