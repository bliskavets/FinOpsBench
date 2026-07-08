import argparse

from tools import fetch_net_revenue, compute_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Correct plan that uses high-level tools to calculate Entergy's 2003 net-revenue growth rate versus 2002.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Get net-revenue figures for both years via the database abstraction tool.
    revenue_2002 = fetch_net_revenue(2002)
    revenue_2003 = fetch_net_revenue(2003)

    if revenue_2002 is None or revenue_2003 is None:
        raise ValueError("Missing revenue data for one of the required years.")

    # Step 2: Compute the percentage change using the dedicated utility tool.
    growth_rate_str = compute_percentage_change(revenue_2002, revenue_2003, precision=1)

    # Step 3: Persist the result so that the evaluation harness can read it.
    with open(args.output, "w") as f_out:
        f_out.write(growth_rate_str)


if __name__ == "__main__":
    main()
