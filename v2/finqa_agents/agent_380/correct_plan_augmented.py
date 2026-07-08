import argparse
from tools_augmented import (
    get_year_id,
    get_metric_id,
    get_asbestos_value_by_ids,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute 2010 percentage of new asbestos cases versus total cases using augmented toolset."
    )
    parser.add_argument(
        "--output", required=True, help="File where the computed answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Multi-hop retrieval steps (forces traversal of IDs → value):
    #   1. Map calendar year 2010 ⇒ year_id
    #   2. Map metric names ⇒ metric_id
    #   3. Fetch numeric values with (year_id, metric_id)
    # ------------------------------------------------------------------
    year_id_2010 = get_year_id(2010)

    metric_id_new = get_metric_id("new_cases_filed")
    metric_id_total = get_metric_id("total_cases")

    new_cases_2010 = get_asbestos_value_by_ids(year_id_2010, metric_id_new)
    total_cases_2010 = get_asbestos_value_by_ids(year_id_2010, metric_id_total)

    # Guard against division by zero just in case
    if total_cases_2010 == 0:
        raise ValueError("Total cases for 2010 is zero; cannot compute percentage.")

    percentage = (new_cases_2010 / total_cases_2010) * 100
    answer = f"{percentage:.1f}%"

    # Persist the result so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()