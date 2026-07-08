import argparse
from pathlib import Path

# Import the augmented tool-set that an agent will eventually rely on.
from tools_augmented import (
    list_companies,
    filter_companies_by_substring,
    get_quarterly_dividends,
    compute_annual_dividend,
    compute_percentage_increase,
)


# ---------------------------------------------------------------------------
# Reference solution (no hidden knowledge, uses only public tools)
# ---------------------------------------------------------------------------

def _identify_target_company() -> str:
    """Return the canonical company name that contains the word "Delphi".

    We purposefully *do not* hard-code the exact name; instead we exercise the
    helper utilities to mimic what an agent must do.
    """
    # 1) Quick sanity check – ensure the DB has some companies.
    companies = list_companies()
    if not companies:
        raise RuntimeError("No companies found in the database – data generation failed.")

    # 2) Narrow the list using the substring filter.
    matches = filter_companies_by_substring("delphi")
    if not matches:
        raise RuntimeError("Could not locate Delphi company via substring search.")
    if len(matches) > 1:
        # In a realistic scenario we would need extra disambiguation.  For the
        # purposes of this task we simply pick the first alphabetical result.
        matches.sort()
    return matches[0]


def solve() -> str:
    """Compute the % increase in Delphi's cash dividend from FY-2015 to FY-2016."""
    company = _identify_target_company()

    # -------------------- FY-2015 --------------------
    q_divs_2015 = get_quarterly_dividends(company, 2015)
    annual_2015 = compute_annual_dividend(q_divs_2015)

    # -------------------- FY-2016 --------------------
    q_divs_2016 = get_quarterly_dividends(company, 2016)
    annual_2016 = compute_annual_dividend(q_divs_2016)

    # ---------------- % Increase --------------------
    pct_increase = compute_percentage_increase(annual_2015, annual_2016)
    return f"{pct_increase}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Correct reference plan (augmented DB)")
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    answer = solve()

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
