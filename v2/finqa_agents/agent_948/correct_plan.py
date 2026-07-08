import argparse

# Import tools built in previous step
from tools import (
    list_available_revenue_categories,
    get_net_revenues_for_category_and_year,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Derive answer using provided tools.")
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # 1. Discover categories just to demonstrate tool usage (not strictly needed)
    _ = list_available_revenue_categories()

    # 2. Pull 2011 figures
    equity_2011 = get_net_revenues_for_category_and_year(
        "equity_securities_excl_icbc", 2011
    )
    total_2011 = get_net_revenues_for_category_and_year("total_net_revenues", 2011)

    # 3. Compute percentage
    answer = compute_percentage(equity_2011, total_2011)

    # 4. Persist answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
