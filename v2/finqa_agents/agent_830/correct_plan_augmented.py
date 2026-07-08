import argparse
from tools_augmented import (
    list_available_dates,
    calculate_percentage_return,
)

# ---------------------------------------------------------------------------
# Correct plan for the *augmented* environment
# ---------------------------------------------------------------------------
# 1. Discover what dates are present in the database so we do not hard-code
#    non-existent strings (robustness against db changes).
# 2. Locate the textual representations for the start and end of the desired
#    five-year window (Dec 31 2010 → Dec 31 2015).
# 3. Use the high-level helper `calculate_percentage_return` TWICE: once for
#    PMI and once for the S&P 500.
# 4. Subtract to obtain the difference and format as a percentage string with
#    two decimals.
# ---------------------------------------------------------------------------

ENTITY_PMI = "PMI"
ENTITY_SP500 = "S&P 500"

TARGET_START_YEAR = 2010
TARGET_END_YEAR = 2015
TARGET_MONTH = 12
TARGET_DAY = 31


def _find_date_string(year: int) -> str:
    """Return the date string in the DB that corresponds to the given
    year-end (Dec 31) for *year*.  Raises if not found.
    """
    for d in list_available_dates():
        # Expected format already in lowercase in DB (e.g. "december 31 2010")
        parts = d.strip().split()
        if len(parts) == 3 and parts[0].lower() == "december" and parts[1] == "31" and int(parts[2]) == year:
            return d.lower()  # use the stored case
    raise RuntimeError(f"Date for December 31 {year} not found in database.")


def compute_difference() -> str:
    start_date = _find_date_string(TARGET_START_YEAR)
    end_date = _find_date_string(TARGET_END_YEAR)

    pmi_return = calculate_percentage_return(ENTITY_PMI, start_date, end_date)
    sp_return = calculate_percentage_return(ENTITY_SP500, start_date, end_date)

    diff = round(pmi_return - sp_return, 2)
    return f"{diff:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_difference()
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()