import argparse

from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_company_metric_value,
    compute_percentage_change,
)


def main() -> None:
    """Derive the percentage change in *segment income* between fiscal 2018
    and 2019 using the *augmented* tool-set.

    The procedure purposefully exercises several tools – even a non-essential
    discovery step – so that a benchmark agent must chain multiple calls.
    """

    parser = argparse.ArgumentParser(
        description="Compute the percentage change in segment income (2018 → 2019)."
    )
    parser.add_argument("--output", required=True, help="Path of the file to write the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) OPTIONAL DISCOVERY – make sure the desired metric exists.
    # ------------------------------------------------------------------
    available_metrics = list_available_metrics()  # ['adjusted ebitda', …, 'segment income']
    target_metric_name = "segment income"
    if target_metric_name not in available_metrics:
        raise RuntimeError(f"Required metric '{target_metric_name}' missing from warehouse.")

    # ------------------------------------------------------------------
    # 2) Translate the human-readable name to an internal *metric_id*.
    # ------------------------------------------------------------------
    metric_id = get_metric_id(target_metric_name)

    # ------------------------------------------------------------------
    # 3) Fetch the company-wide values (segment_id IS NULL) for the two years.
    # ------------------------------------------------------------------
    value_2019 = get_company_metric_value(metric_id, fiscal_year=2019)
    value_2018 = get_company_metric_value(metric_id, fiscal_year=2018)

    # ------------------------------------------------------------------
    # 4) Compute the formatted percentage change.
    # ------------------------------------------------------------------
    answer = compute_percentage_change(value_2019, value_2018, precision=2)

    # ------------------------------------------------------------------
    # 5) Persist so the evaluation harness can compare agent vs. ground-truth.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
