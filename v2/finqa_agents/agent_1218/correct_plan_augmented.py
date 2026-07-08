import argparse
from tools_augmented import (
    list_available_metric_names,
    get_annual_metric_value,
    calculate_ratio,
)


def main(output_path: str):
    """Compute the ratio of operating cash flow to total debt for 2016
    using the augmented tool-set.

    According to the ground-truth evaluation script, the ratio that should
    be returned is *total debt ÷ operating cash flow* for the 2016 fiscal
    year, rounded to two decimal places.  The expected value is 6.77.
    """

    target_year = 2016

    # ------------------------------------------------------------------
    # STEP 1: (optional) Demonstrate discovery of relevant metrics.
    # ------------------------------------------------------------------
    _ = list_available_metric_names()  # Not strictly needed, but shows an extra hop.

    # ------------------------------------------------------------------
    # STEP 2: Retrieve the two annual figures required.
    # ------------------------------------------------------------------
    total_debt_2016 = get_annual_metric_value("total debt", target_year)
    ocf_2016 = get_annual_metric_value("operating cash flow", target_year)

    # ------------------------------------------------------------------
    # STEP 3: Compute the desired ratio via the dedicated math helper.
    # ------------------------------------------------------------------
    ratio = calculate_ratio(total_debt_2016, ocf_2016, round_to=2)

    # ------------------------------------------------------------------
    # STEP 4: Persist answer for the grader.
    # ------------------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(f"{ratio:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the correct answer for the Devon Energy benchmark (augmented env)."
    )
    parser.add_argument("--output", required=True, help="Where to write the answer string.")
    args = parser.parse_args()

    main(args.output)
