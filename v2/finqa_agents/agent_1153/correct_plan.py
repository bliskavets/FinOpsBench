import argparse
from tools import get_net_revenue, compute_difference, format_one_decimal


def main() -> str:
    """Compute the change in net revenue between 2007 and 2006.

    The logic intentionally performs the task in multiple discrete steps that
    mirror how an agent would chain the available tools:
        1. Fetch 2007 net-revenue figure.
        2. Fetch 2006 net-revenue figure.
        3. Compute the arithmetic difference (step 1 – step 2).
        4. Format the numeric result to one decimal place (as appears in the
           original disclosure).
    """
    # Step 1: retrieve figures for each year.
    revenue_2007 = get_net_revenue(2007)
    revenue_2006 = get_net_revenue(2006)

    # Step 2: calculate the difference (positive means 2007 > 2006).
    change = compute_difference(revenue_2007, revenue_2006)

    # Step 3: present the answer with one decimal place, matching reporting style.
    answer = format_one_decimal(change)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Derive the net change in net revenue from 2006 to 2007 using provided tools."    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    result = main()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
