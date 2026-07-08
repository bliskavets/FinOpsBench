import argparse
import os
import sqlite3

# 1️⃣  Make sure the *augmented* database exists **before** we attempt any
#     read-only queries through the tool layer.  We import the generator
#     directly so we can (re)create the DB on-the-fly if needed.
from synthetic_db_generator_augmented import create_database, DEFAULT_DB_PATH

# 2️⃣  Import the high-level abstractions (tools) that the agent will also use.
from tools_augmented import (
    list_all_categories,
    search_categories,
    get_category_id,
    get_total_obligations,
    get_amount_due,
    format_percentage,
)

###############################################################################
# Helper – verify that the Property & Casualty row is present; if not, build  #
# the augmented DB schema + data.                                             #
###############################################################################

def _bootstrap_augmented_db() -> None:
    """Ensure that the full augmented schema & data are available.

    This step is necessary because the evaluation harness may invoke this
    script without first running `synthetic_db_generator_augmented.py`.
    We therefore create (or recreate) the DB in a **write** connection and,
    once done, all subsequent access by the tools will succeed via their
    read-only connections.
    """

    needs_creation = False

    if not os.path.exists(DEFAULT_DB_PATH):
        needs_creation = True
    else:
        # The file exists – perform a lightweight sanity check to see whether
        # the expected category is already present.  If the check fails for
        # any reason (missing table, empty result, etc.) we rebuild.
        try:
            with sqlite3.connect(DEFAULT_DB_PATH) as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT name FROM categories WHERE lower(name) LIKE '%property%';"
                )
                row = cur.fetchone()
                if row is None:
                    needs_creation = True
        except sqlite3.DatabaseError:
            needs_creation = True

    if needs_creation:
        # Recreate the entire DB (idempotent – the generator drops & recreates
        # all objects).
        create_database(DEFAULT_DB_PATH)


###############################################################################
# Main deterministic plan                                                     #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute the requested percentage using the augmented toolset.")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 🔧  Boot-strap DB (guards against missing / stale file)
    # ------------------------------------------------------------------
    _bootstrap_augmented_db()

    # ------------------------------------------------------------------
    # 1) Discover categories (demonstration / sanity)
    # ------------------------------------------------------------------
    _ = list_all_categories()

    # ------------------------------------------------------------------
    # 2) Fuzzy search for the target category name
    # ------------------------------------------------------------------
    matches = search_categories("property")
    if not matches:
        raise RuntimeError("Fuzzy search failed to locate 'Property & Casualty' category")

    target_category_name = matches[0]  # Expecting unique match

    # ------------------------------------------------------------------
    # 3) Resolve numeric id
    # ------------------------------------------------------------------
    category_id = get_category_id(target_category_name)

    # ------------------------------------------------------------------
    # 4) Retrieve aggregate total & <1-year amount
    # ------------------------------------------------------------------
    total_amount = get_total_obligations(category_id)
    lt1y_amount = get_amount_due(category_id, "Less than 1 year")

    # ------------------------------------------------------------------
    # 5) Compute final percentage
    # ------------------------------------------------------------------
    answer = format_percentage(lt1y_amount, total_amount, decimals=1)

    # ------------------------------------------------------------------
    # 6) Persist the answer for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
