import argparse
from tools_augmented import (
    list_companies_by_sector,
    get_first_report_date_in_year,
    get_metric_value,
)


def choose_company(sector: str, target_name_part: str) -> str:
    """Pick a company from *sector* whose name contains *target_name_part*.

    This helper shows how an agent (or here: our scripted solution) can make
    use of a *discovery* tool first (``list_companies_by_sector``) and then
    select the desired entity based on domain knowledge / pattern matching.
    """
    companies = list_companies_by_sector(sector)
    for comp in companies:
        if target_name_part.lower() in comp.lower():
            return comp
    raise ValueError(f"No company with '{target_name_part}' in sector '{sector}'")


def compute_roi(company: str, buy_year: int, sell_year: int) -> float:
    """Compute ROI (%) for *company* between first report dates of the years."""

    buy_date = get_first_report_date_in_year(company, buy_year)
    sell_date = get_first_report_date_in_year(company, sell_year)

    if buy_date is None or sell_date is None:
        raise RuntimeError("Missing report dates for ROI calculation")

    buy_value = get_metric_value(company, buy_date, "cumulative_total_return")
    sell_value = get_metric_value(company, sell_date, "cumulative_total_return")

    if buy_value is None or sell_value is None:
        raise RuntimeError("Missing metric values for ROI calculation")

    return (sell_value - buy_value) / buy_value * 100.0


def main():
    parser = argparse.ArgumentParser(description="Scripted solution using augmented tools")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Discover the company within the semiconductor sector.
    company = choose_company("Semiconductors", "Applied Materials")

    # 2. Compute ROI for investment made in 2012 and sold in 2015.
    roi_pct = compute_roi(company, 2012, 2015)

    answer = f"{round(roi_pct, 1)}%"  # one-decimal formatting per sample answer

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()