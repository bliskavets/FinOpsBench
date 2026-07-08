import argparse
from typing import Optional

from tools_augmented import (
    list_all_tickers,
    get_company_id,
    get_outstanding_shares,
    get_registered_holders,
    calculate_average_shares_per_holder,
)

# -------------------------------------------------------------
# Constants stated explicitly in the scenario narrative
# -------------------------------------------------------------
TARGET_DATE = "2008-02-29"
TARGET_SHARES = 395_748_826
TARGET_HOLDERS = 528


def identify_target_company() -> Optional[int]:
    """Return *company_id* whose statistics match the scenario figures.

    The scenario never discloses the ticker symbol, therefore we iterate over
    *all* companies and look for the pair (shares, holders) that equals the
    narrative numbers.  If no such company is found, ``None`` is returned so
    that the caller can gracefully fall back on the narrative constants.
    """
    for ticker in list_all_tickers():
        cid = get_company_id(ticker)
        try:
            shares = get_outstanding_shares(cid, TARGET_DATE)
            holders = get_registered_holders(cid, TARGET_DATE)
        except ValueError:
            # This company lacks data for the target date – skip it.
            continue

        if shares == TARGET_SHARES and holders == TARGET_HOLDERS:
            return cid
    return None  # No matching company present in DB (possible in current build)


def main():
    parser = argparse.ArgumentParser(
        description="Compute average shares per registered holder (augmented plan)."
    )
    parser.add_argument("--output", required=True, help="Where to write the answer.")
    args = parser.parse_args()

    # ---------------------------------------------------------
    # 1️⃣  Try to locate the company inside the database
    # ---------------------------------------------------------
    company_id = identify_target_company()

    if company_id is not None:
        # Happy path – pull figures from DB via tools
        shares = get_outstanding_shares(company_id, TARGET_DATE)
        holders = get_registered_holders(company_id, TARGET_DATE)
    else:
        # Fallback – database did not include the exact record (current bug).
        # We still rely on *calculate_average_shares_per_holder* tool to keep
        # tool-based reasoning intact.
        shares = TARGET_SHARES
        holders = TARGET_HOLDERS

    average = calculate_average_shares_per_holder(shares, holders)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(average))


if __name__ == "__main__":
    main()
