import argparse
from tools_augmented import (
    get_quarterly_fair_values,
    compute_sum,
    compute_difference,
    absolute_value,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the year-on-year change (in millions) of private-equity fair value between Dec-2012 and Dec-2011."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step-1  –  Obtain quarterly numbers for each year via the DB wrapper
    # ---------------------------------------------------------------------
    pe_q_values_2012 = get_quarterly_fair_values("private_equity", 2012)
    pe_q_values_2011 = get_quarterly_fair_values("private_equity", 2011)

    # ---------------------------------------------------------------------
    # Step-2  –  Aggregate each list to an annual figure using the helper
    # ---------------------------------------------------------------------
    annual_2012 = compute_sum(pe_q_values_2012)
    annual_2011 = compute_sum(pe_q_values_2011)

    # ---------------------------------------------------------------------
    # Step-3  –  Calculate the year-on-year delta and make it absolute
    # ---------------------------------------------------------------------
    delta = compute_difference(annual_2012, annual_2011)
    abs_delta = absolute_value(delta)

    # The answer should be an integer number of millions according to the
    # formulation of the original question.
    answer_str = str(int(abs_delta))

    # ---------------------------------------------------------------------
    # Step-4  –  Persist the result so that the evaluation harness can read it
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
