import argparse, re
from tools import list_cash_flow_categories, list_years_for_category, get_cash_flow_amount


def _identify_investing_outflow_category():
    """Pick the cash-flow line item that refers to net cash used in investing activities.
    We purposely do not hard-code the full name but discover it from the list
    of categories so that the logic mimics what an agent would have to do.
    """
    candidates = list_cash_flow_categories()
    # look for key words.  We allow any capitalisation / spacing variant.
    pattern = re.compile(r"net\s+cash\s+used\s+in\s+investing\s+activities", re.I)
    for cat in candidates:
        if pattern.fullmatch(cat.strip()):
            return cat
    raise RuntimeError("Could not locate the investing-activities outflow category in DB.")


def _pick_years(category: str):
    """Return the pair of years we need: (newer_year, older_year)."""
    years = list_years_for_category(category)
    # Expect at least 2010 and 2009 inside.  We sort ascending, then pick the
    # last (newest) and the previous one.
    if 2010 not in years or 2009 not in years:
        raise RuntimeError("Required fiscal years 2010 and 2009 are missing from DB.")
    return 2010, 2009


def _compute_percentage_change(outflow_new: int, outflow_old: int) -> float:
    """Given signed integers (negative for outflows) compute percentage change
    of absolute values:  (|new| - |old|) / |old| * 100
    """
    abs_new, abs_old = abs(outflow_new), abs(outflow_old)
    return (abs_new - abs_old) / abs_old * 100.0


def main():
    # 1. Identify the right category dynamically.
    category = _identify_investing_outflow_category()

    # 2. Determine the two fiscal years involved.
    year_new, year_old = _pick_years(category)

    # 3. Fetch the numeric amounts from the DB through the abstraction tool.
    amount_new = get_cash_flow_amount(category, year_new)
    amount_old = get_cash_flow_amount(category, year_old)

    # 4. Compute the percentage change using absolute magnitudes.
    pct_change = _compute_percentage_change(amount_new, amount_old)

    # 5. Round to one decimal place to match the disclosure style.
    pct_change_rounded = round(pct_change, 1)

    return f"{pct_change_rounded}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
