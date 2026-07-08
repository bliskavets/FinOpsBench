import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the *augmented* database exists (and has the right schema)
# ---------------------------------------------------------------------------
# We import the generator and execute it unconditionally.  The generator takes
# care of (re-)creating the schema from scratch so that the tables `company`,
# `ipo` and `ipo_proceeds_usage` are always present with the correct rows.
# This solves the runtime error where the earlier, simpler DB (without a
# `company` table) was still on disk, causing look-ups for "Visa" to fail.
# ---------------------------------------------------------------------------

import synthetic_db_generator_augmented as db_gen  # noqa: E402,F401  (needs to come after sys.path changes, ignored here)

DB_PATH = "synthetic_finance.db"

db_gen.main(DB_PATH)  # (re)build the DB so we can safely query it later

# ---------------------------------------------------------------------------
# 2️⃣  Regular imports from the *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    find_company_id,
    list_ipos_for_company,
    list_usage_events_for_ipo,
    get_usage_amount_billions,
    get_net_proceeds_for_ipo,
    compute_percentage,
)

###############################################################################
# Helper functions                                                            #
###############################################################################

def _get_visa_company_id() -> int:
    """Return `company_id` for Visa Inc. Raise if not found."""
    cid = find_company_id("visa")
    if cid is None:
        raise RuntimeError("Could not find company_id for 'Visa'. DB corrupted?")
    return cid


def _get_primary_ipo_id(company_id: int) -> int:
    """Return the first (earliest) IPO id for the given company."""
    ipos = list_ipos_for_company(company_id)
    if not ipos:
        raise RuntimeError(f"No IPOs found for company_id={company_id}.")
    # list_ipos_for_company already orders by date ascending; take the first
    return int(ipos[0]["ipo_id"])


def _find_escrow_usage_id(ipo_id: int) -> int:
    """Find usage_id whose description mentions 'escrow account' (case-insensitive)."""
    for event in list_usage_events_for_ipo(ipo_id):
        if "escrow account" in event["description"].lower():
            return int(event["usage_id"])
    raise RuntimeError("Escrow account usage event not found for the IPO.")


###############################################################################
# Main logic                                                                  #
###############################################################################

def main(output_path: str):
    # Step 1: obtain Visa's company identifier
    visa_cid = _get_visa_company_id()

    # Step 2: pick Visa's (primary) IPO id
    visa_ipo_id = _get_primary_ipo_id(visa_cid)

    # Step 3: locate the usage event related to escrow funding
    escrow_usage_id = _find_escrow_usage_id(visa_ipo_id)

    # Step 4: fetch the numeric amounts (billions USD)
    escrow_amount = get_usage_amount_billions(escrow_usage_id)  # negative value
    net_proceeds = get_net_proceeds_for_ipo(visa_ipo_id)        # positive value

    # Step 5: compute percentage
    answer = compute_percentage(escrow_amount, net_proceeds)

    # Step 6: persist answer
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute portion of Visa IPO proceeds used to fund the escrow account (augmented)."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)
