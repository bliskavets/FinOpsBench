import argparse

# Import augmented tools
from tools_augmented import (
    lookup_year_id,
    lookup_metric_id,
    get_metric_value,
    compute_delta,
    compute_truncated_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Step 1: Resolve surrogate keys for the fiscal years and metric
    # --------------------------------------------------------------
    year_id_2014 = lookup_year_id(2014)
    year_id_2013 = lookup_year_id(2013)
    atoi_metric_id = lookup_metric_id("atoi")

    # --------------------------------------------------------------
    # Step 2: Fetch ATOI values for each year via the fact table
    # --------------------------------------------------------------
    atoi_2014 = get_metric_value(year_id_2014, atoi_metric_id)
    atoi_2013 = get_metric_value(year_id_2013, atoi_metric_id)

    # --------------------------------------------------------------
    # Step 3: Compute absolute change and then percentage improvement
    # --------------------------------------------------------------
    delta = compute_delta(atoi_2014, atoi_2013)
    pct = compute_truncated_percentage(delta, atoi_2013)

    answer = f"{pct}%"

    # --------------------------------------------------------------
    # Persist result for evaluation harness
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
