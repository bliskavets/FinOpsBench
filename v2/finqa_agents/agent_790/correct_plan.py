import argparse

from tools import (
    get_deferred_acquisition_payment,
    get_total_post_compensation,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step-1: Gather the individual numbers for the year of interest (2013)
    year_of_interest = 2013
    deferred_payment = get_deferred_acquisition_payment(year_of_interest)
    total_after_comp = get_total_post_compensation(year_of_interest)

    # Step-2: Convert the raw figures into a percentage of the whole
    answer = compute_percentage(deferred_payment, total_after_comp, decimals=1)

    # Step-3: Persist the result so the evaluation script can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()