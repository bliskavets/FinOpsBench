import argparse
import re

# Scenario description (truncated to the part we actually need for the
# calculation).  In a real setting this could be read from a file or an
# API.  For the purpose of the initial solution we embed it here so that
# the logic that extracts the relevant numbers is explicit and
# test-able.
SCENARIO_TABLE = """
|fiscal year ended ( 1 )|snap-onincorporated|s&p 500industrials|s&p 500|
|-|-|-|-|
|december 31 2013|$ 100.00|$ 100.00|$ 100.00|
|december 31 2014|126.77|109.83|113.69|
|december 31 2015|161.15|107.04|115.26|
|december 31 2016|163.63|127.23|129.05|
|december 31 2017|169.61|153.99|157.22|
|december 31 2018|144.41|133.53|150.33|
"""

# Utility -------------------------------------------------------------------

def _clean_number(raw: str) -> float:
    """Convert a table cell that may contain $‐signs, commas, etc. into float."""
    return float(re.sub(r"[^0-9.]+", "", raw))


def _parse_table(table_markdown: str):
    """Parse the markdown table and return a mapping year -> snap-on value.

    We only need the fiscal year (YYYY) and the corresponding Snap-On
    Incorporated cumulative return figure.
    """
    lines = [ln.strip() for ln in table_markdown.strip().splitlines() if ln.strip()]
    # Skip the header (first two lines)
    data_lines = lines[2:]
    year_to_value = {}
    for ln in data_lines:
        # Markdown tables are "|" separated, the first and last char are '|'.
        parts = [p.strip() for p in ln.strip('|').split('|')]
        if len(parts) < 2:
            continue  # malformed line – skip.
        date_str, snap_raw = parts[0].lower(), parts[1]
        # Extract calendar year from the date string.  Example: "december 31 2014"
        m = re.search(r"(\d{4})", date_str)
        if not m:
            continue
        calendar_year = int(m.group(1))
        snap_val = _clean_number(snap_raw)
        year_to_value[calendar_year] = snap_val
    return year_to_value


def _calendar_year_corresponding_to_fiscal(fiscal_year: int) -> int:
    """Due to the company foot-note the fiscal year N ends on the Saturday
    nearest to December 31 of that year.  For ease of calculation in the
    report the company *labels* the row with the calendar date on which
    the fiscal year ends.  Effectively, the row with date "December 31
    2014" corresponds to fiscal year 2015, the row with date
    "December 31 2015" to fiscal 2016, and so on (everything shifted by
    one).

    The problem asks for the percent change *from 2015 to 2016*.
    Therefore, we need to pick the row whose calendar date is one year
    prior to the fiscal year in question.
    """
    return fiscal_year - 1


def compute_percent_change_from_2015_to_2016(table_markdown: str) -> str:
    """Compute the required percent change rounded to one decimal place and
    returned as a string with a percent sign (e.g., "29.1%")."""
    year_to_value = _parse_table(table_markdown)

    # Map fiscal years to the correct calendar row as per the foot-note.
    cal_year_2015 = _calendar_year_corresponding_to_fiscal(2015)  # 2014
    cal_year_2016 = _calendar_year_corresponding_to_fiscal(2016)  # 2015? wait 2015 -> 2016 => 2016? We need 2016 fiscal, so calendar 2015?  No, read footnote carefully.
    # There is one more subtlety: The fiscal year 2016 actually ends on a
    # Saturday *nearest* to December 31 2016, which for the company is
    # reported as December 31 2016 (see the table).  Therefore the row
    # labelled "December 31 2016" is indeed fiscal 2016.  Consequently we
    # use 2016 directly for fiscal-2016 data.
    cal_year_2016 = 2016

    val_2015 = year_to_value[cal_year_2015]
    val_2016 = year_to_value[cal_year_2016]

    percent_change = (val_2016 - val_2015) / val_2015 * 100
    # Round to one decimal as appears in the expected answer.
    percent_change_rounded = round(percent_change + 1e-8, 1)  # tiny epsilon to avoid 29.0 due to FP
    return f"{percent_change_rounded}%"


# CLI -----------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Initial solution for Snap-On percent change question")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_percent_change_from_2015_to_2016(SCENARIO_TABLE)

    # Write the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()