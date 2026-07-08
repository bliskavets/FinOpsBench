import argparse
from tools_augmented import (
    lookup_metric_source,
    get_cashflow_amount,
    get_reconciliation_amount,
    calculate_percentage,
)

def fetch_metric_value(metric_name: str, year: int) -> float:
    """Given a logical metric name (e.g. "cash from operations") and a year,
    resolve where it lives and pull the numeric value using the appropriate tool.
    This function purposely performs two hops:
      1. discover the storage location via `lookup_metric_source`
      2. fetch the figure from the resolved table using a specialised getter
    """
    table, key = lookup_metric_source(metric_name)

    if table == "cashflow_summary":
        return get_cashflow_amount(year, key)
    elif table == "reconciliation_items":
        return get_reconciliation_amount(year, key)
    else:
        raise RuntimeError(f"Unhandled table '{table}' for metric '{metric_name}'.")


def main(output_path: str):
    # Step 1 – Retrieve the two required 2018 metrics via two-hop resolution
    cash_from_ops_2018 = fetch_metric_value("cash from operations", 2018)
    non_cash_items_2018 = fetch_metric_value("non cash items", 2018)

    # Step 2 – Convert to percentage rounded to whole number
    answer = calculate_percentage(non_cash_items_2018, cash_from_ops_2018)

    # Step 3 – Persist answer for evaluation
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer string.")
    args = parser.parse_args()
    main(args.output)