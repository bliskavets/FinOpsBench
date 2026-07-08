import argparse
from tools import get_ars_fair_value, calculate_percent_change

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the final answer will be written")
    args = parser.parse_args()

    # Step 1: Retrieve the relevant year-end fair values using the provided tools
    fv_2008 = get_ars_fair_value(2008)
    fv_2009 = get_ars_fair_value(2009)

    # Step 2: Compute the percentage change from 2008 to 2009
    pct_change = calculate_percent_change(fv_2008, fv_2009)

    # Step 3: Format the answer with two decimal places followed by the percent symbol
    answer = f"{pct_change:.2f}%"

    # Step 4: Persist the answer to the designated output file
    with open(args.output, "w") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()