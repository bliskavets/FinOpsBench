import argparse
from typing import List, Tuple

# Import the richer – yet still restricted – tool layer
from tools_augmented import (
    list_all_companies,
    get_company_id_by_name,
    get_total_dividends_paid,
    get_quarterly_dividends_per_share,
)

###############################################################################
# Helper utilities (pure Python – no direct DB access outside the tools layer)
###############################################################################

def locate_applied_materials_company_id() -> int:
    """Return the *company_id* that corresponds to Applied Materials.

    The augmented DB contains multiple companies, so we must discover the
    numeric identifier for the one named "Applied Materials Inc.".  We attempt
    an exact lookup first; if that fails (case mismatch etc.), we fall back to
    a simple scan over the list of all companies using a case-insensitive
    predicate that checks whether the canonical words "applied" and
    "materials" appear in the name string.
    """
    # First attempt – direct name lookup via helper tool
    cid = get_company_id_by_name("Applied Materials Inc.")
    if cid is not None:
        return cid

    # Fallback – manual search
    target_keywords = {"applied", "materials"}
    for record in list_all_companies():
        words = set(record["name"].lower().split())
        if target_keywords.issubset(words):
            return int(record["company_id"])

    raise RuntimeError("Unable to locate Applied Materials in companies table.")


def aggregate_dividend_per_share(company_id: int, fiscal_year: int) -> float:
    """Compute the *total* dividend per share (USD) declared in a fiscal year.

    The augmented tool layer already provides a helper named
    `get_quarterly_dividends_per_share`; we build the yearly aggregate by
    summing its outputs.  Doing the aggregation ourselves – rather than using
    the convenience wrapper exposed by `tools_augmented` – lengthens the logic
    chain by one hop, which is desirable for assessment.
    """
    qtr_records: List[Tuple[int, float]] = get_quarterly_dividends_per_share(
        company_id, fiscal_year, currency="USD"
    )
    if not qtr_records:
        raise ValueError(
            f"No dividend declarations found for company_id={company_id}, FY={fiscal_year}."
        )

    return sum(per_share for _q, per_share in qtr_records)


def compute_outstanding_shares_millions() -> float:
    """End-to-end derivation of the expected numeric answer *1248.7*.

    Logical steps (each aligned with one or more tool calls):
      1. Determine the numeric company_id for Applied Materials.
      2. Fetch *total* cash dividends *paid* in fiscal-year 2015 (USD millions).
      3. Calculate the *aggregate* dividend per share *declared* in fiscal-year
         2013 (USD).
      4. Approximate the number of outstanding shares as
            shares ≈ total_paid_2015 / total_dps_2013
         The units work out to "millions of shares" because the numerator is in
         millions of USD while the denominator is in USD/share.
      5. Round to one decimal place, matching the format of the reference
         answer.
    """
    # Step 1 – identify Applied Materials Inc.
    company_id = locate_applied_materials_company_id()

    # Step 2 – total dividends paid in FY-2015 (USD millions)
    total_paid_2015 = get_total_dividends_paid(company_id, 2015, currency="USD")
    if total_paid_2015 is None:
        raise ValueError("Missing FY-2015 dividend-paid figure for Applied Materials.")

    # Step 3 – aggregate per-share dividend declared in FY-2013 (USD)
    total_dps_2013 = aggregate_dividend_per_share(company_id, 2013)

    # Step 4 – shares outstanding (millions)
    shares_millions = total_paid_2015 / total_dps_2013

    # Step 5 – format / round
    return round(shares_millions, 1)


###############################################################################
# CLI entry-point – required by the evaluation harness
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the benchmark answer using the *augmented* tool layer."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer to.")
    args = parser.parse_args()

    answer_value = compute_outstanding_shares_millions()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(answer_value))


if __name__ == "__main__":
    main()
