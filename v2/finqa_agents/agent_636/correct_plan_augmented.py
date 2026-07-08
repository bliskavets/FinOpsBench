import argparse
import os
import sqlite3

# Import the augmented DB generator *as a module* so we can call its helpers
# programmatically (without spawning a new Python process).
import synthetic_db_generator_augmented as db_gen

from tools_augmented import (
    list_all_obligation_names,
    find_obligation_ids_by_name,
    get_obligation_name,
    get_total_amount_for_obligation,
    get_aggregate_total_contractual_obligations,
)

DB_PATH = "synthetic_finance.db"
TARGET_KEY_PHRASE = "long-term debt".lower()


def _db_has_augmented_schema(path: str = DB_PATH) -> bool:
    """Return *True* iff the SQLite file at *path* already conforms to the
    *augmented* schema (i.e. it contains an `obligations` table with a primary
    key named **obligation_id** and an `amounts_by_period` table).
    """
    if not os.path.exists(path):
        return False

    try:
        with sqlite3.connect(path) as conn:
            cur = conn.cursor()
            # 1️⃣  obligations table with the correct PK column name
            cur.execute("PRAGMA table_info(obligations);")
            col_names = {row[1] for row in cur.fetchall()}
            if "obligation_id" not in col_names:
                return False

            # 2️⃣  amounts_by_period table must exist as well
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='amounts_by_period';"
            )
            if cur.fetchone() is None:
                return False
    except sqlite3.DatabaseError:
        # Corrupted or incompatible file – force regeneration
        return False

    return True


def _ensure_augmented_db(path: str = DB_PATH) -> None:
    """Make sure the *augmented* version of the synthetic DB exists on disk.

    If an older / simpler schema is detected (or the file is missing entirely),
    we *re-create* the database in-place by invoking the helper functions from
    `synthetic_db_generator_augmented.py`.
    """
    if _db_has_augmented_schema(path):
        return  # nothing to do

    # (Re)build the DB from scratch – borrow the logic from the generator.
    print("[correct_plan_augmented] Regenerating synthetic DB with the augmented schema …")
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    db_gen.create_schema(cur)
    db_gen.populate_core_data(cur)
    db_gen.populate_noise_data(cur)

    conn.commit()
    conn.close()


def locate_long_term_debt_obligation_id() -> int:
    """Locate the *obligation_id* corresponding to **long-term debt
    obligations** via a *multi-hop* search strategy."""

    # Hop 1 ─ confirm that the wording exists anywhere in the corpus
    names = list_all_obligation_names()
    if not any(TARGET_KEY_PHRASE in n.lower() for n in names):
        raise RuntimeError("Could not find any obligation containing 'long-term debt'.")

    # Hop 2 ─ broad search by the generic keyword "debt"
    candidate_ids = find_obligation_ids_by_name("debt")
    if not candidate_ids:
        raise RuntimeError("No obligation IDs matched the word 'debt'.")

    # Hop 3 ─ refine to the specific long-term debt obligation
    for oid in candidate_ids:
        full_name = get_obligation_name(oid)
        if full_name and TARGET_KEY_PHRASE in full_name.lower():
            return oid

    raise RuntimeError("Failed to pinpoint the obligation row for long-term debt.")


def compute_share_of_long_term_debt() -> str:
    """Compute the percentage share that **long-term debt obligations** make up
    of *total* contractual obligations.  The result is rounded to the nearest
    integer and returned as a string with a percent sign (e.g. "64%")."""

    lt_debt_id = locate_long_term_debt_obligation_id()

    lt_debt_total = get_total_amount_for_obligation(lt_debt_id)
    if lt_debt_total is None:
        raise RuntimeError("Total amount for long-term debt is missing in the DB.")

    aggregate_total = get_aggregate_total_contractual_obligations()
    if aggregate_total == 0:
        raise ZeroDivisionError("Overall contractual obligations sum to zero.")

    percentage = round(lt_debt_total / aggregate_total * 100)
    return f"{percentage}%"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the answer for the contractual-obligations question (augmented plan)."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Ensure we are operating on the *augmented* version of the synthetic DB.
    _ensure_augmented_db(DB_PATH)

    answer = compute_share_of_long_term_debt()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()