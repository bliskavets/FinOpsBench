import argparse
import math

from tools_augmented import (
    get_company_id_by_name,
    get_plan_id,
    get_contribution_amount_thousand,
    get_multi_employer_total_for_company_year,
)


# ---------------------------------------------------------------------------
# CORE LOGIC ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def compute_pension_percentage(company_name: str, year: int) -> str:
    """Compute the percentage of *pension-plan* contributions out of the
    *total multi-employer* contributions for the requested company & year.

    The function performs several hops through the public tools so that an
    agent replicating these steps must stitch together partial information:

    1) Translate the *human* company name into its internal *company_id*.
    2) Translate the *human* plan name ("Pension Plan") into its *plan_id*.
    3) Retrieve the pension amount for the given year via the plan_id.
    4) Retrieve the aggregate multi-employer amount for the company & year.
    5) Compute the percentage with an *upward* rounding to one decimal place.

    The formatted string (e.g. "23.1%") is returned.
    """
    # Step 1 — company_id
    company_id = get_company_id_by_name(company_name)
    if company_id == 0:
        raise ValueError(f"Company '{company_name}' not found in the database.")

    # Step 2 — plan_id
    plan_id = get_plan_id(company_id, "Pension Plan")
    if plan_id == 0:
        raise ValueError("Pension Plan not found for the specified company.")

    # Step 3 — pension amount (thousands)
    pension_thousands = get_contribution_amount_thousand(plan_id, year)

    # Step 4 — aggregate multi-employer total (thousands)
    total_thousands = get_multi_employer_total_for_company_year(company_id, year)
    if total_thousands == 0:
        raise ValueError("Total multi-employer contributions missing; cannot compute percentage.")

    # Step 5 — percentage with upward rounding to 0.1%
    raw_percent = pension_thousands / total_thousands * 100.0
    rounded_percent = math.ceil(raw_percent * 10) / 10

    return f"{rounded_percent:.1f}%"


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2017 pension-to-total percentage for SLG using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = compute_pension_percentage("SL Green Realty Corp", 2017)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
