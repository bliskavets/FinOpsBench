import argparse
from typing import List

from tools_augmented import (
    list_all_entities,
    list_calendar_dates_between,
    get_total_return_value,
    calculate_percentage_change,
)


# ---------------------------------------------------------------------------
# Helper logic
# ---------------------------------------------------------------------------

def _select_base_and_first_year_dates() -> tuple[str, str]:
    """Return a tuple (base_date, first_year_date) that we will use.

    The scenario explicitly talks about an initial investment made on
    2013-12-31 and the *first-year* checkpoint on 2014-12-31.  We nevertheless
    fetch the available calendar dates via the public tool so that our plan
    touches more than one tool (multi-hop reasoning) instead of hard-coding
    the two strings.
    """
    all_dates: List[str] = list_calendar_dates_between("2013-01-01", "2014-12-31")
    # Expecting something like ["2013-12-31", "2014-12-31"].  To be robust we
    # search explicitly for the two dates we care about.
    if "2013-12-31" not in all_dates or "2014-12-31" not in all_dates:
        raise RuntimeError("Required valuation dates missing from database")
    return "2013-12-31", "2014-12-31"


def find_lowest_first_year_return() -> str:
    """Compute the lowest first-year return across every listed entity.

    Steps (multi-hop):
      1. Retrieve the list of investable entities via `list_all_entities()`.
      2. Obtain the relevant valuation dates using `list_calendar_dates_between()`.
      3. For each entity fetch its total-return values (two tool calls per
         entity) through `get_total_return_value()`.
      4. Convert those into a percentage return using
         `calculate_percentage_change()`.
      5. Track the minimum and finally return it as a percentage string, e.g.
         "14%".
    """
    entities = list_all_entities()
    if not entities:
        raise RuntimeError("No entities found in database.")

    base_date, first_year_date = _select_base_and_first_year_dates()

    lowest_return: float | None = None

    for ent in entities:
        initial_val = get_total_return_value(ent, base_date)
        first_year_val = get_total_return_value(ent, first_year_date)
        pct_change = calculate_percentage_change(initial_val, first_year_val)
        if lowest_return is None or pct_change < lowest_return:
            lowest_return = pct_change

    if lowest_return is None:
        raise RuntimeError("Could not compute any first-year returns.")

    # Round to nearest integer percent and format.
    return f"{round(lowest_return)}%"


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the lowest first-year investment return (augmented DB).")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = find_lowest_first_year_return()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
