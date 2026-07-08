import argparse
from tools import (
    get_net_interest_revenue,
    get_total_revenues_net_of_interest_expense,
    compute_percentage,
    round_to_whole,
    format_as_percentage_string,
)


def main():
    """Derive the answer strictly via the public tools interface.

    Steps:
        1. Fetch Net Interest Revenue for 2010.
        2. Fetch Total Revenues net of Interest Expense for 2010.
        3. Compute the percentage share of Net Interest Revenue in Total Revenues.
        4. Round to the nearest whole number.
        5. Format as a percentage string and persist to the requested output path.
    """
    parser = argparse.ArgumentParser(description="Compute the requested financial percentage and store it.")
    parser.add_argument("--output", required=True, help="Path to write the final answer string (e.g., '87%').")
    args = parser.parse_args()

    # Step 1 & 2: Retrieve necessary numeric values from the database via tools.
    net_interest_2010 = get_net_interest_revenue(2010)
    total_revenue_net_2010 = get_total_revenues_net_of_interest_expense(2010)

    # Step 3: Calculate the raw percentage.
    raw_pct = compute_percentage(part=net_interest_2010, whole=total_revenue_net_2010)

    # Step 4: Round to the nearest whole number for reporting conventions.
    rounded_pct = round_to_whole(raw_pct)

    # Step 5: Convert to a nicely formatted percentage string.
    answer_str = format_as_percentage_string(rounded_pct)

    # Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
