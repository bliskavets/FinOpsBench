import argparse
from typing import List, Dict

from tools import (
    list_acquisitions,
    get_acquisition_financials,
    compute_implied_total_value,
)


# ---------------------------------------------------------------------------
# Helper functions (kept local to this file – NOT published as tools)
# ---------------------------------------------------------------------------

def _find_prc_jv_acquisition(acqs: List[Dict]) -> Dict:
    """Given a list of acquisition rows (dicts), identify the PRC JV deal.

    Heuristics (in priority order):
        1. Percent acquired == 65.0 (the only such deal in our dataset for June-2010)
        2. Target string contains common PRC/JV markers ("PRC", "Foshan", "Sanshui", "JV")
        3. Fallback – if only one acquisition is present, return it.
    """
    # First pass: look for the 65-percent deal.
    for row in acqs:
        fin = get_acquisition_financials(row["id"])
        if abs(fin["percent_acquired"] - 65.0) < 1e-6:
            return {**row, **fin}

    # Second pass: keyword matching.
    keywords = ("prc", "foshan", "sanshui", "jv")
    for row in acqs:
        if any(kw in row["target"].lower() for kw in keywords):
            fin = get_acquisition_financials(row["id"])
            return {**row, **fin}

    # Fallback: single candidate.
    if len(acqs) == 1:
        row = acqs[0]
        fin = get_acquisition_financials(row["id"])
        return {**row, **fin}

    raise RuntimeError("Unable to uniquely identify the PRC JV acquisition in June 2010.")


def _format_answer(value: float) -> str:
    """Format numeric answer with one decimal place (trim trailing .0)."""
    s = f"{value:.1f}"
    return s[:-2] if s.endswith(".0") else s


# ---------------------------------------------------------------------------
# Main execution entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the implied value of the PRC JV acquisition (June 2010).")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # 1. Fetch all acquisitions that closed in June 2010.
    june_2010_acqs = list_acquisitions(month=6, year=2010)

    # 2. Isolate the PRC JV deal.
    prc_deal = _find_prc_jv_acquisition(june_2010_acqs)

    # 3. Compute the implied 100 % value.
    implied_value = compute_implied_total_value(
        cash_consideration_musd=prc_deal["cash_consideration_musd"],
        percent_acquired=prc_deal["percent_acquired"],
    )

    # 4. Format and persist the answer.
    answer_str = _format_answer(implied_value)
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
