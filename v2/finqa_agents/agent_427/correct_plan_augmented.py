import argparse
import os
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# External, task-specific helper layer – hides all SQL from user-level logic.
# ---------------------------------------------------------------------------
from tools_augmented import (
    DB_PATH,
    list_agreements,
    get_agreement_id,
    list_cost_categories,
    get_category_id,
    list_components,
    get_component_id,
    get_amount_for_component,
    add_amounts,
)

# The augmented DB generator (we will invoke it on-the-fly if the existing
# SQLite file does NOT contain the required data / schema).
import synthetic_db_generator_augmented as db_gen

# ---------------------------------------------------------------------------
# Constants derived directly from the *question wording*.
# ---------------------------------------------------------------------------
TARGET_YEARS: List[int] = [2017, 2016, 2015]
AGREEMENT_NAME: str = "Transportation and Storage Agreement"
CATEGORY_NAME: str = "Transportation and Storage Costs"
COMPONENT_NAMES: List[str] = ["Transportation Fees", "Storage Fees"]

# ---------------------------------------------------------------------------
# Helper: ensure we are pointing at **the augmented DB schema**.
# ---------------------------------------------------------------------------

def _db_contains_augmented_schema() -> bool:
    """Return True iff the current DB already has the agreements table *and*
    the specific "Transportation and Storage Agreement" row. If not, we must
    (re)generate the augmented DB so that downstream tool-calls work.
    """
    if not os.path.exists(DB_PATH):
        return False

    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='agreements';"
        )
        if cur.fetchone() is None:
            return False

        cur.execute(
            "SELECT 1 FROM agreements WHERE name = ? LIMIT 1;", (AGREEMENT_NAME,)
        )
        row = cur.fetchone()
        return row is not None
    except sqlite3.DatabaseError:
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _ensure_augmented_db():
    """Create the augmented database *iff* it is missing / outdated."""
    if not _db_contains_augmented_schema():
        # (Re)create from scratch – this is idempotent because the generator
        # deletes/overwrites where necessary.
        db_gen.create_augmented_database(DB_PATH)

# ---------------------------------------------------------------------------
# Helper – resolve internal component IDs exactly once.
# ---------------------------------------------------------------------------

def _resolve_component_ids() -> List[int]:
    """Retrieve the internal IDs for Transportation & Storage Fee components."""

    # 1️⃣  Agreement ➡️  agreement_id
    if AGREEMENT_NAME not in list_agreements():
        raise RuntimeError(
            f"Agreement '{AGREEMENT_NAME}' missing after DB initialisation."
        )
    agreement_id = get_agreement_id(AGREEMENT_NAME)
    if agreement_id is None:
        raise RuntimeError("Unable to resolve agreement_id – DB corrupted.")

    # 2️⃣  Category ➡️  category_id
    if CATEGORY_NAME not in list_cost_categories(agreement_id):
        raise RuntimeError(
            f"Category '{CATEGORY_NAME}' missing inside agreement '{AGREEMENT_NAME}'."
        )
    category_id = get_category_id(CATEGORY_NAME)
    if category_id is None:
        raise RuntimeError("Failed to fetch category_id – DB integrity issue.")

    # 3️⃣  Components ➡️  component_ids
    available_components = list_components(category_id)
    missing = set(COMPONENT_NAMES) - set(available_components)
    if missing:
        raise RuntimeError(f"Component(s) {missing} not present in target category.")

    comp_ids = []
    for comp_name in COMPONENT_NAMES:
        cid = get_component_id(comp_name)
        if cid is None:
            raise RuntimeError(f"Could not resolve id for component '{comp_name}'.")
        comp_ids.append(cid)

    return comp_ids

# ---------------------------------------------------------------------------
# Main – follow the multi-hop logic that an agent is expected to mimic.
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(
        description=(
            "Compute the sum of transportation & storage costs for fiscal years "
            "2017, 2016 and 2015 using the *augmented* tool-set."
        )
    )
    parser.add_argument("--output", required=True, help="Output file (text)")
    args = parser.parse_args()

    # 0️⃣  Guarantee we are working with the correct (augmented) DB schema.
    _ensure_augmented_db()

    # 1️⃣  Resolve component IDs once (agreement ➡️ category ➡️ components).
    transportation_id, storage_id = _resolve_component_ids()

    # 2️⃣  Collect the yearly figures for both components.
    collected_values: List[float] = []
    for year in TARGET_YEARS:
        for comp_id in (transportation_id, storage_id):
            collected_values.append(get_amount_for_component(comp_id, year))

    # 3️⃣  Aggregate with the helper – takes care of rounding.
    total_cost = add_amounts(collected_values)

    # 4️⃣  Persist answer for evaluation harness.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(total_cost))


if __name__ == "__main__":
    main()
