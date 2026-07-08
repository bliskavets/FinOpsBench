import argparse
from typing import List

from tools_augmented import (
    list_all_subsidiaries,
    get_ownership_percentage,
    get_revenues,
    get_shareholders_equity,
)


def subsidiaries_below_50() -> List[str]:
    """Return subsidiary names where ownership percentage is < 50%."""
    subs = []
    for name in list_all_subsidiaries():
        try:
            pct = get_ownership_percentage(name)
        except Exception:
            # If for any reason the ownership % cannot be fetched, skip the subsidiary.
            continue
        if pct < 50:
            subs.append(name)
    return subs


def main() -> str:
    year_of_interest = 2000

    total_revenues = 0.0
    total_equity = 0.0

    # Step-1: identify all <50%-owned subsidiaries
    target_subsidiaries = subsidiaries_below_50()

    # Step-2: aggregate their 2000 revenues & shareholders' equity
    for sub in target_subsidiaries:
        try:
            rev = get_revenues(sub, year_of_interest)
            eq = get_shareholders_equity(sub, year_of_interest)
        except Exception:
            # Skip subsidiaries lacking either data point
            continue
        total_revenues += rev
        total_equity += eq

    # Step-3: compute revenue per dollar of shareholder equity
    if total_equity == 0:
        raise ValueError("Total equity calculated as zero; cannot divide by zero.")

    ratio = total_revenues / total_equity

    # Step-4: round to two decimals and format as a dollar amount string
    answer = f"$ {ratio:.2f}"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    result = main()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
