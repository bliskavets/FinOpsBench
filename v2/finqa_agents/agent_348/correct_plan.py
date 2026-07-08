import argparse
from tools import get_net_revenue_for_year, calculate_percentage_change

def main():
    parser = argparse.ArgumentParser(description="Compute correct answer using provided tools")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1: Retrieve net revenue figures for 2010 and 2011 via the abstraction layer.
    revenue_2010 = get_net_revenue_for_year(2010)
    revenue_2011 = get_net_revenue_for_year(2011)

    # Step 2: Compute absolute percentage change from 2010 to 2011.
    percent_change = calculate_percentage_change(revenue_2010, revenue_2011)

    # Step 3: Format to one decimal place followed by the percent sign, per expected answer format.
    answer = f"{percent_change:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()