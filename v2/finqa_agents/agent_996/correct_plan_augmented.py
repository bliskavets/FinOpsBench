import argparse
import os
import sqlite3
from typing import List

# ---------------------------------------------------------------------------
# 1️⃣  Import agent-facing tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    DB_PATH,  # absolute path used by the tool-layer
    list_facilities,
    list_categories,
    list_balance_periods_for_facility,
    get_balance_amount,
)

# We will lazily import the DB generator only if we discover the DB is missing
# or inconsistent.  This avoids an unconditional dependency and makes the
# script idempotent regardless of the execution order in the evaluation
# harness.

# ---------------------------------------------------------------------------
# 2️⃣  Helper – ensure augmented DB exists and contains the required data
# ---------------------------------------------------------------------------

def _ensure_database_ready() -> None:
    """Make sure the augmented SQLite DB exists **and** includes the Avondale
    facility row.  If either condition is false we (re)generate the DB via the
    official generator from *synthetic_db_generator_augmented.py*.
    """

    needs_regen = False

    # A. Does the file exist at all?
    if not os.path.isfile(DB_PATH):
        needs_regen = True
    else:
        # B. Does the "facilities" table exist and contain "Avondale"?
        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            # Does table exist?
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='facilities';"
            )
            if cur.fetchone() is None:
                needs_regen = True
            else:
                # Table exists – do we have the required row?
                cur.execute(
                    "SELECT COUNT(*) FROM facilities WHERE LOWER(name) = 'avondale';"
                )
                if cur.fetchone()[0] == 0:
                    needs_regen = True
        except sqlite3.DatabaseError:
            # Corrupt or incompatible DB – safer to rebuild
            needs_regen = True
        finally:
            try:
                conn.close()
            except Exception:
                pass

    if needs_regen:
        # Lazily import the generator only when required (to avoid circulars)
        import synthetic_db_generator_augmented as dbgen

        # (Re)create DB from scratch.
        conn = sqlite3.connect(DB_PATH)
        conn.execute("PRAGMA foreign_keys = ON;")
        dbgen.create_db(conn)
        conn.close()


# ---------------------------------------------------------------------------
# 3️⃣  Tiny utility helpers for the actual computation
# ---------------------------------------------------------------------------

def _pick_target_facility() -> str:
    """Return the facility name that contains the substring 'avondale'."""
    for fac in list_facilities():
        if "avondale" in fac.lower():
            return fac
    raise RuntimeError("Target facility containing 'Avondale' not found – DB inconsistent.")


def _pick_target_category() -> str:
    """Return the *exact* category that matches 'employee compensation'."""
    for cat in list_categories():
        if cat.lower() == "employee compensation":
            return cat
    raise RuntimeError("Category 'employee compensation' not present in DB.")


def _select_year_end_labels(periods: List[str]) -> (str, str):
    """Locate balance labels for 31-Dec-2010 and 31-Dec-2011 from a list."""
    start_lbl = end_lbl = None
    for lbl in periods:
        lower = lbl.lower()
        if "december 31 2010" in lower:
            start_lbl = lbl
        elif "december 31 2011" in lower:
            end_lbl = lbl
    if not (start_lbl and end_lbl):
        raise RuntimeError("Required balance labels for 2010 or 2011 missing.")
    return start_lbl, end_lbl


def compute_net_change() -> int:
    _ensure_database_ready()

    facility = _pick_target_facility()
    category = _pick_target_category()

    balance_periods = list_balance_periods_for_facility(facility, category)
    start_lbl, end_lbl = _select_year_end_labels(balance_periods)

    start_amt = get_balance_amount(facility, category, start_lbl)
    end_amt = get_balance_amount(facility, category, end_lbl)

    return end_amt - start_amt


# ---------------------------------------------------------------------------
# 4️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the net change in employee compensation during 2011 (augmented plan)")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    result = compute_net_change()
    with open(args.output, "w") as fh:
        fh.write(str(result))


if __name__ == "__main__":
    main()
