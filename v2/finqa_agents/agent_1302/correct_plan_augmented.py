import argparse

from tools_augmented import (
    get_category_cost_for_year,
    compute_percentage_change,
    compute_difference,
)


CATEGORY_NAME = "data center cost"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the change in percentage-points of data-center cost between two fiscal spans."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1) Retrieve nominal cost values for fiscal years 2012, 2013 and 2014
    # ---------------------------------------------------------------------
    cost_2012 = get_category_cost_for_year(CATEGORY_NAME, 2012)
    cost_2013 = get_category_cost_for_year(CATEGORY_NAME, 2013)
    cost_2014 = get_category_cost_for_year(CATEGORY_NAME, 2014)

    if None in (cost_2012, cost_2013, cost_2014):
        raise ValueError("Failed to obtain all required yearly costs from the database.")

    # ---------------------------------------------------------------------
    # 2) Compute the year-over-year percentage changes
    # ---------------------------------------------------------------------
    pct_change_2014_vs_2013 = compute_percentage_change(cost_2014, cost_2013)
    pct_change_2013_vs_2012 = compute_percentage_change(cost_2013, cost_2012)

    # ---------------------------------------------------------------------
    # 3) Determine the difference in percentage points between the two spans
    # ---------------------------------------------------------------------
    diff = compute_difference(pct_change_2014_vs_2013, pct_change_2013_vs_2012)

    # ---------------------------------------------------------------------
    # 4) Serialise the answer (integer if applicable) and persist to file
    # ---------------------------------------------------------------------
    if diff.is_integer():
        answer_str = str(int(diff))
    else:
        answer_str = str(diff).rstrip("0").rstrip(".")

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()