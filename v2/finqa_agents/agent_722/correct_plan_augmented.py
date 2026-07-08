import argparse

from tools_augmented import (
    get_metric_value_in_millions,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
# Constants that encode the *human* view of the problem.  These strings/years
# are part of the natural-language scenario and are therefore legitimate to
# hard-code in the deterministic "oracle" solution.
# ---------------------------------------------------------------------------

METRIC_NAME = "gross_liability_unrecognized_tax_benefits_balance_eoy"
YEAR_PREVIOUS = 2015
YEAR_CURRENT = 2016


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # -----------------------------------------------------------------------
    # Step 1: Fetch the metric value for each year *in millions of USD*.
    #         Internally, this triggers the following hop sequence:
    #           a) resolve metric_id & year_id
    #           b) pull raw amount + unit
    #           c) convert into the standard unit (millions)
    # -----------------------------------------------------------------------
    value_prev_musd = get_metric_value_in_millions(YEAR_PREVIOUS, METRIC_NAME)
    value_curr_musd = get_metric_value_in_millions(YEAR_CURRENT, METRIC_NAME)

    # -----------------------------------------------------------------------
    # Step 2: Compute the year-over-year percentage change using the helper.
    # -----------------------------------------------------------------------
    answer = compute_percentage_change(value_prev_musd, value_curr_musd)

    # -----------------------------------------------------------------------
    # Step 3: Persist so the evaluation harness can pick it up.
    # -----------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
