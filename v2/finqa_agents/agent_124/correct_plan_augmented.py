import argparse
from typing import List

# Import augmented tools that perform higher-hop data access
from tools_augmented import (
    search_companies,
    get_company_id,
    list_statement_years,
    get_statement_id,
    get_line_item_amount,
)

# ---------------------------------------------------------------------------
# Helper functions that execute the reasoning path step-by-step
# ---------------------------------------------------------------------------

TARGET_KEYWORD = "Entergy Arkansas"  # fragment we know from the scenario
TARGET_LINE_ITEM = "net_revenue"      # financial metric of interest
TARGET_STATEMENT_TYPE = "income_statement"


def locate_company() -> str:
    """Return the *exact* legal name of the target company.

    We only know that the official name contains the words
    "Entergy Arkansas".  We therefore perform a keyword search and take the
    first match that looks correct.
    """
    candidates: List[str] = search_companies(TARGET_KEYWORD)
    if not candidates:
        raise RuntimeError("No company name matched the keyword search.")
    # If more than one match is returned, pick the one that most closely
    # matches the full keyword (case-insensitive substring match length)
    candidates.sort(key=lambda n: len(n))  # shortest full name first
    return candidates[0]


def fetch_net_revenue(company_id: int, year: int) -> float:
    """Retrieve the net-revenue amount (in millions) for a specific year."""
    statement_id = get_statement_id(company_id, year, TARGET_STATEMENT_TYPE)
    return get_line_item_amount(statement_id, TARGET_LINE_ITEM)


def compute_delta(net_2015: float, net_2016: float) -> float:
    """Return the rounded change between two annual figures."""
    return round(net_2016 - net_2015, 1)


# ---------------------------------------------------------------------------
# main() – orchestrates the full plan with explicit tool usage
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute Entergy Arkansas, Inc.'s change in net revenue (2016 vs. 2015) using augmented tools.",
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # 1. Identify the exact company name via keyword search
    company_name = locate_company()

    # 2. Translate the name into its internal numeric ID
    company_id = get_company_id(company_name)

    # 3. Verify that both 2015 and 2016 income statements exist
    available_years = list_statement_years(company_id, TARGET_STATEMENT_TYPE)
    if not {2015, 2016}.issubset(set(available_years)):
        raise RuntimeError("Required fiscal years are missing for the company.")

    # 4. Retrieve the net-revenue figures for each year
    net_2015 = fetch_net_revenue(company_id, 2015)
    net_2016 = fetch_net_revenue(company_id, 2016)

    # 5. Compute the year-over-year change
    delta = compute_delta(net_2015, net_2016)

    # 6. Persist the answer as plain text
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(delta))


if __name__ == "__main__":
    main()
