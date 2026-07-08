import argparse

from tools_augmented import (
    get_metric_id_by_name,
    get_metric_value,
    compute_difference,
    format_as_percentage,
)


def main(output_path: str) -> str:
    """Solve the task *using the augmented tool-set* and persist the answer.

    Steps (all performed through tools in tools_augmented.py):
        1.   Resolve the internal metric_id for "Effective Tax Rate".
        2.   Pull the GAAP effective tax rates for 2016 and 2015.
        3.   Compute the difference (percentage-point change).
        4.   Format as a human-readable percentage string (e.g., "1.7%").
    """
    # ------------------------------------------------------------------
    # 1) Identify the metric ID the database uses for "Effective Tax Rate"
    # ------------------------------------------------------------------
    metric_id = get_metric_id_by_name("Effective Tax Rate")

    # --------------------------------------------------------------
    # 2) Retrieve GAAP values for the two years of interest
    # --------------------------------------------------------------
    rate_2016 = get_metric_value(2016, metric_id, basis_code="GAAP")
    rate_2015 = get_metric_value(2015, metric_id, basis_code="GAAP")

    # ---------------------------------------------
    # 3) Compute the percentage-point difference
    # ---------------------------------------------
    diff = compute_difference(rate_2016, rate_2015, decimals=1)

    # ---------------------------------------------
    # 4) Format and write the answer
    # ---------------------------------------------
    answer = format_as_percentage(diff, decimals=1)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan script (augmented) – computes the answer using the provided tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    main(args.output)
