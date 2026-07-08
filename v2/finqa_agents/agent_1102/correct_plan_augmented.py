import argparse
from tools_augmented import (
    compute_net_long_term_debt,
    calculate_percent_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1: Pull the *net* long-term debt (gross + unamortized discounts) for
    #         each year via the augmented tool set.  compute_net_long_term_debt
    #         itself performs two internal tool calls—one to fetch the gross
    #         amount and another to fetch the specific adjustment—thereby
    #         satisfying the multi-hop requirement of the environment.
    debt_net_2012 = compute_net_long_term_debt(2012)
    debt_net_2013 = compute_net_long_term_debt(2013)

    # Step 2: Calculate the percentage change from 2012 → 2013.
    pct_change = calculate_percent_change(debt_net_2012, debt_net_2013)

    # Step 3: Format the answer to one decimal place followed by a percent sign.
    answer = f"{round(pct_change, 1)}%"

    # Step 4: Persist the answer so that the test harness can read it.
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
