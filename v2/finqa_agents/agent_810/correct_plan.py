import argparse
from tools import list_available_years, get_amortized_revenue_amount


def compute_total_last_three_years() -> int:
    """Compute the total amount amortized to revenue across the latest three
    years for which we have data (amounts are already in millions).

    Strategy:
        1. Ask the database (via the tool) which fiscal years are present.
        2. Sort those years in descending order and keep the most recent three.
        3. For each of those years, fetch the amortized-to-revenue amount via
           the dedicated tool.
        4. Sum the three amounts and return the result.
    """
    years_available = list_available_years()          # Tool call #1
    if len(years_available) < 3:
        raise RuntimeError(
            "Database does not contain at least three years of amortized data."
        )

    # Identify the latest three years (e.g., 2009, 2008, 2007)
    last_three_years = sorted(years_available, reverse=True)[:3]

    # Fetch and sum their respective amounts (Tool call #2+)
    total = 0
    for yr in last_three_years:
        amt = get_amortized_revenue_amount(yr)       # Tool call
        total += amt

    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer_int = compute_total_last_three_years()
    answer_str = str(answer_int)  # The question expects the amount *in millions* as string

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
