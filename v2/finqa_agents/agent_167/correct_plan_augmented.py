import argparse
from tools_augmented import (
    search_companies,
    get_company_id,
    get_metric_code_by_name,
    get_report_id,
    get_metric_value,
)


def compute_ratio(val_2002: float, val_2001: float) -> float:
    """Return rounded ratio 2002 / 2001 to two decimals."""
    if val_2001 == 0:
        raise ZeroDivisionError("Division by zero while computing ratio.")
    return round(val_2002 / val_2001, 2)


def plan() -> float:
    """Multi-step retrieval of the impairment-adjustment ratio using augmented tools."""
    # 1. Identify the target company via fuzzy search
    company_matches = search_companies("duke")
    if not company_matches:
        raise RuntimeError("Target company not found via search.")
    company_name = company_matches[0]  # Expecting "Duke Realty Corporation"

    # 2. Map to internal company_id
    company_id = get_company_id(company_name)

    # 3. Obtain the metric_code for impairment adjustment
    metric_code = get_metric_code_by_name("impairment_adjustment")

    # 4. Locate the report IDs for the two comparison years
    report_2001 = get_report_id(company_id, 2001)
    report_2002 = get_report_id(company_id, 2002)

    # 5. Fetch numeric (absolute) metric values from those reports
    val_2001 = get_metric_value(report_2001, metric_code)
    val_2002 = get_metric_value(report_2002, metric_code)

    # 6. Compute the required ratio (2002 / 2001)
    return compute_ratio(val_2002, val_2001)


def main(output_path: str):
    ratio = plan()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute impairment adjustment ratio using augmented DB tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()
    main(args.output)
