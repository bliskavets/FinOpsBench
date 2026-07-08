import argparse

from tools import get_net_revenues_for_year, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()

    # Step 1: fetch total net revenues for 2016 and 2017
    net_rev_2016 = get_net_revenues_for_year(2016)
    net_rev_2017 = get_net_revenues_for_year(2017)

    # Step 2: compute growth rate from 2016 to 2017
    growth_pct = calculate_percentage_change(net_rev_2016, net_rev_2017)

    # Step 3: format the answer as required (e.g., "6.3%")
    answer = f"{growth_pct}%"

    # Persist the result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()