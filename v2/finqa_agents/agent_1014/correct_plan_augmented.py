import argparse
from tools_augmented import (
    list_fiscal_years,
    get_line_item_amount,
    compute_percentage_increase,
)

# Constants that define precisely what data we need to pull
STATEMENT_NAME = "schedule_iii"
LINE_CODE = "additions_dep_amort_exp"
YEAR_BASE = 2004
YEAR_NEW = 2005

def _format_percentage(value: float) -> str:
    """Return a string such as "1.33%" with *two* decimals.

    Filings occasionally omit a leading zero for sub-unit percentages (e.g. ".75%"),
    however the present answer (1.33%) is >1 so we keep the normal formatting.
    """
    return f"{value:.2f}%".lstrip("0")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer is written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Verify that the needed fiscal years are available.
    # ------------------------------------------------------------------
    available_years = list_fiscal_years()
    if YEAR_BASE not in available_years or YEAR_NEW not in available_years:
        raise ValueError("Database does not contain both 2004 and 2005 fiscal years.")

    # ------------------------------------------------------------------
    # 2. Extract the specific line-item amounts from the detailed statement.
    # ------------------------------------------------------------------
    amount_2004 = get_line_item_amount(YEAR_BASE, STATEMENT_NAME, LINE_CODE)
    amount_2005 = get_line_item_amount(YEAR_NEW, STATEMENT_NAME, LINE_CODE)

    # ------------------------------------------------------------------
    # 3. Compute the percentual increase, truncated to two decimals.
    # ------------------------------------------------------------------
    pct_increase = compute_percentage_increase(amount_2004, amount_2005)

    # ------------------------------------------------------------------
    # 4. Format exactly as expected and write to the output file.
    # ------------------------------------------------------------------
    answer = _format_percentage(pct_increase)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
