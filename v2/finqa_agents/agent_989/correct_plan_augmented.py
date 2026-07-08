import argparse
from tools_augmented import (
    list_available_years,
    list_metric_categories,
    fetch_equity_metrics,
    calculate_percentage_change,
)


def main(output_path: str):
    """Derive the percentage change in AOCE between 2006 and 2007 using only the
    abstractions exposed in *tools_augmented.py*.
    """
    # ----- 1) Discover what data is present (navigation step) -----------------
    available_years = list_available_years()
    if 2006 not in available_years or 2007 not in available_years:
        raise RuntimeError("The required years are absent from the database.")

    # Verify that the Equity category exists (another hop / sanity-check)
    if "equity" not in [c.lower() for c in list_metric_categories()]:
        raise RuntimeError("Equity metrics are missing – cannot proceed.")

    # ----- 2) Retrieve AOCE numbers for both years ---------------------------
    equity_metrics_2006 = fetch_equity_metrics(2006)  # returns a dict
    equity_metrics_2007 = fetch_equity_metrics(2007)

    try:
        aoce_2006 = equity_metrics_2006["AOCE"]
        aoce_2007 = equity_metrics_2007["AOCE"]
    except KeyError as e:
        raise KeyError("AOCE metric missing for one of the target years") from e

    # ----- 3) Compute percentage change --------------------------------------
    pct_change = calculate_percentage_change(aoce_2006, aoce_2007)
    answer = f"{pct_change}%"

    # ----- 4) Persist the result for the evaluation harness ------------------
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    main(args.output)
