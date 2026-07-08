import argparse

from tools import fetch_net_revenue, compute_growth_rate


def main():
    parser = argparse.ArgumentParser(
        description="Compute growth rate in net revenue from 2009 to 2010 using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer string will be written.")
    args = parser.parse_args()

    # Step-1: Gather the two pieces of data via the abstraction layer (tools).
    revenue_2009 = fetch_net_revenue(2009)
    revenue_2010 = fetch_net_revenue(2010)

    # Step-2: Use the dedicated helper to compute the growth rate.
    growth_rate = compute_growth_rate(revenue_2009, revenue_2010)

    # Step-3: Prepare the final, human-readable answer.
    answer = f"{growth_rate}%"

    # Persist the answer so the evaluation harness can pick it up.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
