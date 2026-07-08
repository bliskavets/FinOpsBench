import argparse
from typing import List, Tuple

# Import ONLY the public surface of the augmented tools layer.
from tools_augmented import (
    list_facilities_with_loc_limit,
    get_raw_loc_limit,
    get_raw_outstanding_loc,
    convert_to_usd,
    calculate_percentage_available,
)

REPORT_DATE = "2007-12-31"  # ISO formatted cut-off date demanded by the task
TARGET_LIMIT_USD = 150.0      # The scenario text says the LOC cap is 150 million USD
TOLERANCE = 1e-6              # Small epsilon for floating-point comparisons


def _select_relevant_facility() -> str:
    """Return the *single* facility whose USD-denominated LOC cap equals
    150 million – this is the one referred to in the narrative.  Although the
    synthetic DB now contains several LOC-enabled facilities, only the U.S.
    committed bank credit facility matches the 150 million figure.  We locate
    it in a data-driven way so the plan remains valid even if row ordering
    changes.
    """
    for facility in list_facilities_with_loc_limit():
        # Fetch the raw limit (may be non-USD) and convert it.
        raw_amt, raw_ccy = get_raw_loc_limit(facility)
        limit_usd = convert_to_usd(raw_amt, raw_ccy, REPORT_DATE)
        if abs(limit_usd - TARGET_LIMIT_USD) <= TOLERANCE:
            return facility
    raise RuntimeError("No facility with a 150 million USD LOC limit found.")


def main() -> str:
    # 1. Identify the correct credit facility in a *data-dependent* manner.
    facility_name = _select_relevant_facility()

    # 2. Pull the LOC limit (convert to USD if necessary).
    limit_amt, limit_ccy = get_raw_loc_limit(facility_name)
    limit_usd = convert_to_usd(limit_amt, limit_ccy, REPORT_DATE)

    # 3. Pull the outstanding LOC on the same date (convert to USD if needed).
    out_amt, out_ccy = get_raw_outstanding_loc(facility_name, REPORT_DATE)
    outstanding_usd = convert_to_usd(out_amt, out_ccy, REPORT_DATE)

    # 4. Compute availability percentage.
    pct_available = calculate_percentage_available(limit_usd, outstanding_usd)

    # 5. Format exactly as required (one decimal place plus % sign).
    answer = f"{pct_available:.1f}%"  # e.g. "86.7%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Deterministic reference solution (augmented DB version)")
    parser.add_argument("--output", required=True, help="Path to write the answer string to.")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(result)
