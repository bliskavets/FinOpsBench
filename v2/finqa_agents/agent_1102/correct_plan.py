import argparse
from tools import (
    get_total_long_term_debt_net,
    calculate_percent_change,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1: Retrieve the needed figures for 2012 and 2013
    debt_2012 = get_total_long_term_debt_net(2012)
    debt_2013 = get_total_long_term_debt_net(2013)

    # Step 2: Compute the percentage change (2012 ➜ 2013)
    percent_change = calculate_percent_change(debt_2012, debt_2013)

    # Step 3: Format the answer to one decimal place followed by a percent sign
    answer = f"{round(percent_change, 1)}%"

    # Step 4: Write the result to the required output path
    with open(args.output, "w") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()
