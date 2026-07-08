import argparse
from tools import (
    get_revenue_for_year,
    calculate_percentage_growth,
    format_percentage,
)


def main(output_path: str) -> str:
    """Compute revenue growth from 2013 to 2014 using provided tools.

    Steps:
        1. Fetch 2014 revenue.
        2. Fetch 2013 revenue.
        3. Calculate percentage growth via helper.
        4. Format the percentage to one decimal place.
        5. Persist answer to ``output_path`` and also return it.
    """
    # Step 1 & 2 – retrieve the necessary numeric facts from the DB through tools
    revenue_2014 = get_revenue_for_year(2014)
    revenue_2013 = get_revenue_for_year(2013)

    if revenue_2014 is None or revenue_2013 is None:
        raise ValueError("Required revenue figures are missing from the database.")

    # Step 3 – derive the growth rate
    growth_pct = calculate_percentage_growth(revenue_2014, revenue_2013)

    # Step 4 – human-readable formatting (one decimal place + % sign)
    answer = format_percentage(growth_pct, decimals=1)

    # Step 5 – write out the answer so the evaluation harness can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
