import argparse
from pathlib import Path

# Import the tools the agent will also have access to
from tools import get_all_report_dates, get_company_return_on_date


def choose_latest_date(dates):
    """Given an iterable of ISO‐formatted dates, return the chronologically last one."""
    # ISO 8601 lexical order matches chronological order for full dates (YYYY-MM-DD)
    return max(dates)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # STEP 1 – obtain all available report dates from the database
    all_dates = get_all_report_dates()
    if not all_dates:
        raise RuntimeError("No report dates found in the synthetic database – cannot proceed.")

    # STEP 2 – determine the most recent report date
    latest_date = choose_latest_date(all_dates)

    # STEP 3 – fetch cumulative total returns for both entities on that date
    abiomed_return = get_company_return_on_date("abiomed inc", latest_date)
    nasdaq_return = get_company_return_on_date("nasdaq composite index", latest_date)

    if abiomed_return is None or nasdaq_return is None:
        raise RuntimeError("Missing return data for one of the companies on the latest date.")

    # STEP 4 – compare and formulate the answer
    answer = "yes" if abiomed_return > nasdaq_return else "no"

    # STEP 5 – persist the answer
    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()