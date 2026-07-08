import argparse
import os

# ---------------------------------------------------------------------------
# We rely on the *augmented* tool-set but must guarantee that the corresponding
# SQLite database has already been generated **with** the extra tables
# (price_types, macro_events, …).  In some evaluation pipelines the minimal
# database from `synthetic_db_generator.py` may already exist which would lack
# those tables.  To avoid a runtime failure we eagerly (re-)generate the
# augmented DB before doing any work.  The generator is *idempotent* – it first
# removes any stale file – so calling it unconditionally is safe and cheap.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_db  # ensures fresh DB

# The tools interact with a file named `synthetic_finance.db` located in the
# same directory.  Regenerate it right here so that subsequent imports work.
_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")
create_db(_DB_PATH)

# Now import the augmented tools – the tables they expect definitely exist.
from tools_augmented import (
    list_indices,           # discovery (optional)
    list_price_types,       # discovery (optional)
    get_index_id,           # name → id
    get_price_type_id,      # price-type → id
    get_price,              # core data retrieval
    calculate_return,       # math
    format_percentage,      # pretty-printing
)


def main():
    parser = argparse.ArgumentParser(
        description="Reference solution using the augmented toolset (resilient version)"
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. (Optional) Exploration – demonstrates the helper functions an
    #    agent could use but is not required for the numerical result.
    # ------------------------------------------------------------------
    _ = list_indices()
    _ = list_price_types()

    # ------------------------------------------------------------------
    # 2. Translate human-readable labels → internal ids.
    # ------------------------------------------------------------------
    index_name = "s&p 500 index"
    index_id = get_index_id(index_name)
    price_type_id = get_price_type_id("rebased")

    # ------------------------------------------------------------------
    # 3. Fetch purchase-date and sale-date prices.
    # ------------------------------------------------------------------
    initial_price = get_price(index_id, price_type_id, "12/31/04")
    final_price   = get_price(index_id, price_type_id, "12/31/06")

    # ------------------------------------------------------------------
    # 4. Compute ROI and format as a percentage string.
    # ------------------------------------------------------------------
    roi_percent = calculate_return(initial_price, final_price)
    answer = format_percentage(roi_percent, decimals=1)  # -> '21.5%'

    # ------------------------------------------------------------------
    # 5. Persist answer for evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
