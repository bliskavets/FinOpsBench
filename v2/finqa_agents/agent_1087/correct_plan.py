import argparse
from datetime import datetime
from tools import (
    fetch_closing_price,
    fetch_holders_of_record,
    calculate_market_cap,
)


def _iso(date_readable: str) -> str:
    """Convert a date like 'March 28, 2005' into ISO 'YYYY-MM-DD'."""
    return datetime.strptime(date_readable, "%B %d, %Y").strftime("%Y-%m-%d")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Task-specific constants derived from the scenario description
    target_date_readable = "March 28, 2005"
    target_date_iso = _iso(target_date_readable)

    # Two-hop retrieval through the exposed tool functions
    closing_price = fetch_closing_price(target_date_iso)
    holders = fetch_holders_of_record(target_date_iso)

    # Final arithmetic step (third hop)
    market_cap = calculate_market_cap(closing_price, holders)

    answer_str = f"$ {market_cap:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
