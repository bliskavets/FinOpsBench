import argparse

from tools import get_net_revenue_for_year, calculate_difference


def main():
    """Orchestrate the correct plan using predefined tools to obtain the answer.

    Steps
    -----
    1. Fetch 2016 net revenue (in millions) via `get_net_revenue_for_year`.
    2. Fetch 2015 net revenue (in millions).
    3. Use `calculate_difference` to compute 2016 – 2015.
    4. Persist the result as a plain string to the requested output path.
    """

    parser = argparse.ArgumentParser(description="Compute net change in net revenue for 2016 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written.")
    args = parser.parse_args()

    # --- Step 1 & 2: Acquire data from the database through abstraction tools ---
    revenue_2016 = get_net_revenue_for_year(2016)
    revenue_2015 = get_net_revenue_for_year(2015)

    if revenue_2016 is None or revenue_2015 is None:
        raise ValueError("Necessary revenue figures not present in database.")

    # --- Step 3: Compute the year-over-year change ---
    net_change = calculate_difference(revenue_2016, revenue_2015)

    # --- Step 4: Output the answer ---
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()