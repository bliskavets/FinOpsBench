import argparse
from tools_augmented import (
    get_company_id,
    list_metric_types,
    get_metric_value,
    calculate_percentage_change,
    format_percentage,
)

# Constants specific to the question
COMPANY_NAME = "royal caribbean cruises ltd ."
METRIC_TYPE = "indexed_total_return"
LABEL_START = "12/14"
LABEL_END = "12/15"


def main(output_path: str):
    """Derive the 2014→2015 percentage change for Royal Caribbean Cruises Ltd."""

    # 1. Resolve internal company identifier
    company_id = get_company_id(COMPANY_NAME)

    # (Optional sanity-check) verify the metric we need exists. Not strictly necessary
    # for getting the answer but demonstrates an additional hop.
    available_metrics = list_metric_types(company_id)
    if METRIC_TYPE not in available_metrics:
        raise RuntimeError(
            f"Metric '{METRIC_TYPE}' not found for {COMPANY_NAME}. Available: {available_metrics}"
        )

    # 2. Pull the two indexed-total-return numbers
    start_value = get_metric_value(company_id, METRIC_TYPE, LABEL_START)
    end_value = get_metric_value(company_id, METRIC_TYPE, LABEL_END)

    # 3. Compute percentage change
    pct_change = calculate_percentage_change(start_value, end_value)

    # 4. Format to single-decimal percentage string
    answer = format_percentage(pct_change, decimals=1)

    # 5. Persist answer for evaluation harness
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute Royal Caribbean Cruises Ltd. percentage change between 12/14 and 12/15 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()
    main(args.output)
