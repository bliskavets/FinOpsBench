import argparse
from typing import List

from tools_augmented import (
    list_companies,
    list_fiscal_years,
    list_available_categories,
    get_amount,
)


# ---------------------------------------------------------------------------
# Helper functions – each one is a *reasoning* hop an agent would also need.
# ---------------------------------------------------------------------------

def find_target_company() -> str:
    """Return the company whose name contains the token "zimmer" (case-insens.)"""
    candidates: List[str] = [c for c in list_companies() if "zimmer" in c.lower()]
    if not candidates:
        raise RuntimeError("Could not locate Zimmer Holdings in the company list.")
    if len(candidates) > 1:
        # Prefer exact match if several contain the substring
        for c in candidates:
            if c.strip().lower() == "zimmer holdings":
                return c
        raise RuntimeError(f"Ambiguous Zimmer company candidates: {candidates}")
    return candidates[0]


def select_fiscal_year(company: str) -> int:
    """Pick the fiscal year 2002 if present for the chosen company."""
    years = list_fiscal_years(company)
    if 2002 not in years:
        raise RuntimeError(f"Fiscal year 2002 not found for {company}. Available: {years}")
    return 2002


def find_total_category(company: str, fy: int) -> str:
    """Locate the category that represents *total contractual obligations*."""
    cats = list_available_categories(company, fy)
    candidates = [c for c in cats if "total" in c.lower() and "contractual" in c.lower()]
    if not candidates:
        raise RuntimeError("No total contractual obligations category found.")
    if len(candidates) > 1:
        # Exact match if possible
        for c in candidates:
            if c.strip().lower() == "total contractual obligations":
                return c
        raise RuntimeError(f"Ambiguous total categories: {candidates}")
    return candidates[0]


def compute_percentage(company: str, fy: int, category: str) -> float:
    total = get_amount(company, fy, category, "total")
    lt1y  = get_amount(company, fy, category, "less_than_1_year")
    if total in (None, 0):
        raise ValueError("Invalid total amount – cannot compute percentage.")
    if lt1y is None:
        raise ValueError("<1-year amount missing – cannot compute percentage.")
    return (lt1y / total) * 100.0


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    company = find_target_company()
    fiscal_year = select_fiscal_year(company)
    category = find_total_category(company, fiscal_year)
    pct = compute_percentage(company, fiscal_year, category)

    answer = f"{pct:.2f}%"  # two decimal places

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
