import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Local imports – high-level helper tools and DB builder
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    search_segments_by_name,
    list_metrics_for_segment,
    get_metric_value,
    list_available_top_n_values,
    get_top_customers_share_percent,
    compute_sales_amount,
)

# We import the DB generator so that we can (re)build the database on-the-fly
# if it is missing or incomplete.  This makes the script idempotent and fixes
# the runtime failure observed when the DB had not yet been created.
try:
    from synthetic_db_generator_augmented import build_augmented_database
except ImportError:  # pragma: no cover – defensive, should always be present
    build_augmented_database = None  # type: ignore

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _database_exists_and_has_segments() -> bool:
    """Return True if the SQLite DB file exists *and* contains at least one
    row in the `segments` table.  False otherwise (including the case where the
    table is missing)."""
    path = Path(DB_PATH)
    if not path.exists():
        return False

    # Check whether `segments` table exists and has rows
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='segments';")
            table_exists = cur.fetchone()[0] == 1
            if not table_exists:
                return False
            cur.execute("SELECT COUNT(*) FROM segments;")
            has_rows = cur.fetchone()[0] > 0
            return has_rows
    except sqlite3.Error:
        # Any SQLite error implies DB not in expected state
        return False


def _ensure_database_ready() -> None:
    """Guarantee that the augmented database is built and populated.

    If the DB is missing or lacks the `segments` data, rebuild it *in-place*
    by invoking `build_augmented_database()` from the generator module.
    """
    if _database_exists_and_has_segments():
        return  # Nothing to do – DB already fine

    if build_augmented_database is None:
        raise RuntimeError(
            "Database not ready and generator module unavailable. Cannot continue."
        )

    # Build (or rebuild) the DB
    build_augmented_database(DB_PATH)

    # Sanity check afterwards
    if not _database_exists_and_has_segments():
        raise RuntimeError("Failed to build a valid augmented database.")


# ---------------------------------------------------------------------------
# Main solving logic (uses only public tool functions)
# ---------------------------------------------------------------------------

def choose_target_segment() -> str:
    """Heuristic selector that tries to locate the segment related to
    Home & Networks Mobility.  Falls back gracefully to the first segment if
    no fuzzy match is found."""
    # Preferred: fuzzy-search by display name
    candidates = search_segments_by_name("home") + search_segments_by_name("network")
    if candidates:
        return candidates[0][0]

    # Fallback: first available segment id
    segments = list_business_segments()
    if not segments:
        raise RuntimeError("No business segments found in the database even after rebuild.")
    return segments[0]


def main(output_path: str):
    # 0️⃣  Make sure DB is built and contains the required data
    _ensure_database_ready()

    # 1️⃣  Identify the relevant business segment
    segment_id = choose_target_segment()

    # 2️⃣  Verify NET_SALES metric exists for 2008, then fetch it
    metrics_2008 = list_metrics_for_segment(segment_id, 2008)
    if "NET_SALES" not in metrics_2008:
        raise RuntimeError(f"NET_SALES metric missing for segment {segment_id} in 2008.")
    net_sales_2008 = get_metric_value(segment_id, 2008, "NET_SALES")

    # 3️⃣  Ensure the share for TOP-5 customers is present and retrieve it
    if 5 not in list_available_top_n_values(segment_id, 2008):
        raise RuntimeError(f"Top-5 customer share missing for segment {segment_id} in 2008.")
    share_pct = get_top_customers_share_percent(segment_id, 2008, 5)

    # 4️⃣  Compute the absolute sales amount (in millions)
    amount_millions = compute_sales_amount(net_sales_2008, share_pct)

    # 5️⃣  Format exactly as expected
    answer = f"$ {amount_millions} million"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer using augmented tools (robust version).")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()
    main(args.output)
