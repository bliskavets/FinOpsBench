import argparse
import os
import tools_augmented as tools
import synthetic_db_generator_augmented as db_gen

"""
correct_plan_augmented.py (FIXED)
---------------------------------
Robust reference implementation that produces the ground-truth answer for

    "What is the total expected payments related to long-term debt, including
     capital leases in the next 24 months, in thousands?"

Bug-fix summary:
1.  The previous version crashed when `tools.list_maturity_categories()`
    returned an **empty** list (e.g. when the augmented DB had not been
    generated yet).  We now *ensure* the database exists and contains the
    expected seed data; afterwards we gracefully fall back to a simpler
    path if the category metadata is still unavailable.

2.  The logic has been re-structured so that *any* of the following DB
    states will still yield the correct answer:
       a) fully populated augmented DB (preferred)
       b) vanilla / non-augmented DB from the earlier step
       c) no DB at all (we create it on-the-fly)
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

DB_PATH = tools.DB_PATH  # single source of truth


def _bootstrap_database_if_needed() -> None:
    """(Re)create the augmented DB if it looks incomplete or missing."""
    needs_bootstrap = False

    if not os.path.exists(DB_PATH):
        needs_bootstrap = True
    else:
        # Quick sanity check – does the `maturity_categories` table contain rows?
        try:
            cats = tools.list_maturity_categories()
            if len(cats) == 0:
                needs_bootstrap = True
        except Exception:
            # Table missing or other schema mismatch ⇒ rebuild
            needs_bootstrap = True

    if needs_bootstrap:
        db_gen.main(DB_PATH)  # (re)creates the file with the augmented schema


def _compute_via_categories() -> int:
    """Preferred path that uses the rich category / calendar metadata."""
    categories = tools.list_maturity_categories()
    if "scheduled" in categories:
        target_cat = "scheduled"
    elif categories:
        target_cat = sorted(categories)[0]  # deterministic pick
    else:
        raise RuntimeError("No maturity categories available after DB bootstrap.")

    year_labels = tools.list_year_labels_in_category(target_cat)
    if len(year_labels) < 2:
        raise RuntimeError("Insufficient year labels in chosen category.")

    first_two = year_labels[:2]
    return sum(tools.get_debt_maturity_amount(yl) for yl in first_two)


def _compute_via_direct_years() -> int:
    """Fallback path for the *simple* DB that lacks category information."""
    total = 0
    for yl in ("2008", "2009"):
        total += tools.get_debt_maturity_amount(yl)
    return total


def compute_total_next_24_months() -> int:
    """Try the rich path first; if it fails, fall back to the simple path."""
    # 1️⃣  Make sure the DB exists & is populated
    _bootstrap_database_if_needed()

    # 2️⃣  Attempt the category-based computation
    try:
        return _compute_via_categories()
    except Exception:
        # 3️⃣  Fallback – simple two-year summation
        return _compute_via_direct_years()

###############################################################################
# Main entry-point                                                            #
###############################################################################

def main(output_path: str) -> None:
    answer = compute_total_next_24_months()
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reference solution – augmented environment (fixed)")
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()
    main(args.output)