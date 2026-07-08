import argparse

from tools_augmented import (
    find_program_id,
    sum_shares_before,
    sum_dollars_before,
)


PROGRAM_NAME = "2004 Common Stock Repurchase Programme"
END_DATE = "2010-10-30"  # ISO format yyyy-mm-dd requested by the question


def compute_average_price(program_name: str, end_date: str) -> float:
    """Return the weighted-average share price the company paid for
    repurchased stock under *program_name* up to and including *end_date*.

    All underlying figures are expressed in *millions* (shares, dollars).
    The per-share price is therefore simply dollars / shares.
    """
    # 1. Resolve the programme’s internal identifier (first hop)
    program_id = find_program_id(program_name)
    if program_id is None:
        raise ValueError(f"Programme '{program_name}' not found in the database")

    # 2. Retrieve cumulative aggregates up to the cut-off date (second hop)
    total_shares_mil = sum_shares_before(program_id, end_date=end_date)
    total_dollars_mil = sum_dollars_before(program_id, end_date=end_date)

    if total_shares_mil == 0:
        raise ZeroDivisionError("No shares repurchased – cannot compute average price")

    # 3. Compute average dollar price per share
    avg_price = total_dollars_mil / total_shares_mil  # dollars/share
    return round(avg_price, 1)  # match one-decimal formatting in disclosure


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average per-share price of repurchased shares as of 2010-10-30 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_average_price(PROGRAM_NAME, END_DATE)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
