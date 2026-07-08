import argparse

from tools_augmented import (
    search_metric_descriptions,
    get_metric_value,
    calculate_percentage_change,
)


def find_metric_code_for_natural_gas_marketed() -> str:
    """Utility helper that discovers the metric_code corresponding to
    *Natural gas marketed* by inspecting metric descriptions via the public
    search tool.  The function is deliberately separated to illustrate an
    additional reasoning hop that an agent must replicate.
    """
    candidates = search_metric_descriptions("marketed")
    # We expect more than one potential match in a realistic setting; choose
    # the one whose description matches exactly (case-insensitive) "Natural gas marketed".
    for item in candidates:
        if item["description"].strip().lower() == "natural gas marketed":
            return item["metric_code"]
    # Fallback: if an exact match was not found, raise to make the failure loud.
    raise ValueError("Could not locate metric code for 'Natural gas marketed'.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage difference in natural gas marketed volumes between 2010 and 2011 using augmented tools.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1 – Discover the correct metric_code via text search
    # ---------------------------------------------------------------------
    metric_code = find_metric_code_for_natural_gas_marketed()

    # ---------------------------------------------------------------------
    # Step 2 – Retrieve numeric values for 2010 and 2011
    # ---------------------------------------------------------------------
    value_2010 = get_metric_value(metric_code, 2010)
    value_2011 = get_metric_value(metric_code, 2011)

    # ---------------------------------------------------------------------
    # Step 3 – Calculate the percentage change from 2010 → 2011
    # ---------------------------------------------------------------------
    answer = calculate_percentage_change(original_value=value_2010, new_value=value_2011)

    # ---------------------------------------------------------------------
    # Step 4 – Persist the answer for the evaluation harness
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
