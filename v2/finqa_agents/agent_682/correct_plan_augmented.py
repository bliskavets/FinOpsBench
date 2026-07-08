import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite database is present (and has the Biolucent row)
# ---------------------------------------------------------------------------
# We *re-generate* the DB every time this script is executed so that we are not
# reliant on external ordering of steps within the evaluation harness.  This
# removes the previous failure mode where the DB was missing and therefore the
# lookup for "bio" returned an empty list.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_augmented_db  # type: ignore

# ---------------------------------------------------------------------------
# Public tools that the agent will ultimately rely on (and that we must use
# here to mirror the multi-hop reasoning chain).
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_acquisition_by_name,
    get_final_purchase_price,
    get_allocation_for_category,
    calculate_percentage,
)


###############################################################################
# Helper – build (or rebuild) the database in the expected location           #
###############################################################################

def _ensure_database_exists() -> None:
    """(Re)create the augmented finance DB so subsequent tool calls succeed."""
    db_path = Path(__file__).parent / "synthetic_finance.db"
    build_augmented_db(db_path)


###############################################################################
# Main entry-point                                                            #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compute the portion of the final purchase price related to developed technology for the Biolucent acquisition."
    )
    parser.add_argument("--output", required=True, help="File where the answer string should be written")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 0️⃣  Guarantee the DB is in place before we invoke any tools.
    # ---------------------------------------------------------------------
    _ensure_database_exists()

    # ---------------------------------------------------------------------
    # 1️⃣  Locate the acquisition ID for Biolucent via partial-name search.
    # ---------------------------------------------------------------------
    matches = search_acquisition_by_name("bio")  # expected → [{'id': 1, 'name': 'Biolucent'}]
    if not matches:
        raise RuntimeError("Could not locate acquisition that matches 'bio'.")

    bio_acq_id = matches[0]["id"]

    # ---------------------------------------------------------------------
    # 2️⃣  Retrieve the two key monetary amounts.
    # ---------------------------------------------------------------------
    final_purchase_price = get_final_purchase_price(bio_acq_id)
    developed_tech_alloc = get_allocation_for_category(bio_acq_id, "developed technology and know how")

    # ---------------------------------------------------------------------
    # 3️⃣  Express the allocation as a percentage of the total purchase price.
    # ---------------------------------------------------------------------
    answer_str = calculate_percentage(developed_tech_alloc, final_purchase_price, decimals=1)

    # ---------------------------------------------------------------------
    # 4️⃣  Persist answer for the evaluator.
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()
