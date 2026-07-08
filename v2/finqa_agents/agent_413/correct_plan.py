import argparse
from pathlib import Path

# Import the high-level tools that wrap the SQLite DB
from tools import (
    find_financial_metric,
    get_metric_value_for_year,
    calculate_percentage_change,
)


# ---------------------------------------------------------------------------
# Core logic that an agent could also discover by chaining the same tools.
# ---------------------------------------------------------------------------

def main(output_path: Path):
    # 1) Locate the metric ID for the row we care about.
    target_keyword = "comprehensive income attributable to nbcuniversal"
    matches = find_financial_metric(target_keyword)
    if not matches:
        raise ValueError("Target metric not found in the database.")

    # For this synthetic DB, there should be exactly one match; take the first.
    metric_id, _metric_name = matches[0]

    # 2) Fetch the required yearly values.
    val_2015 = get_metric_value_for_year(metric_id, 2015)
    val_2014 = get_metric_value_for_year(metric_id, 2014)

    if val_2015 is None or val_2014 is None:
        raise ValueError("Missing data for one of the years.")

    # 3) Compute the percentage change, rounded to the nearest whole number.
    pct_change = calculate_percentage_change(val_2015, val_2014, rounded=True)

    # 4) Format as required by the question (e.g., "13%").
    answer = f"{int(pct_change)}%"

    # 5) Persist the answer.
    output_path.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()
    main(Path(args.output))
