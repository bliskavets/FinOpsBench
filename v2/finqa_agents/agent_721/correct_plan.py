import argparse
from tools import get_first_report_date_in_year, get_cumulative_return


def compute_roi(company: str, buy_year: int, sell_year: int) -> float:
    """Compute ROI (%) for `company` bought first report date in `buy_year` and
    sold first report date in `sell_year`. The function assumes cumulative
    total-return index values are stored in the DB and can be obtained through
    the helper tools.
    """
    buy_date = get_first_report_date_in_year(company, buy_year)
    sell_date = get_first_report_date_in_year(company, sell_year)

    if buy_date is None:
        raise ValueError(f"No report date found for {company} in {buy_year}")
    if sell_date is None:
        raise ValueError(f"No report date found for {company} in {sell_year}")

    buy_value = get_cumulative_return(company, buy_date)
    sell_value = get_cumulative_return(company, sell_date)

    if buy_value is None or sell_value is None:
        raise ValueError("Missing cumulative return values for the selected dates")

    roi_pct = (sell_value - buy_value) / buy_value * 100.0
    return roi_pct


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    company = "Applied Materials"
    buy_year = 2012
    sell_year = 2015

    roi = compute_roi(company, buy_year, sell_year)
    answer = f"{round(roi, 1)}%"  # format with one decimal as per expected output

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
