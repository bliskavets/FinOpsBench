import argparse
import os
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Synthetic (augmented) database generator
# -----------------------------------------------------------------------------
#  In the augmented version we model a more realistic finance-reporting schema
#  that separates segments, metrics, and the individual yearly financial facts.
#  Additional, irrelevant rows/metrics are inserted so that an agent has to pick
#  the correct combination of rows to answer the target question.
# -----------------------------------------------------------------------------

DB_DEFAULT_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper data prepared in code – this is *synthetic* and does not come directly
# from the original table, except for the three key values required to answer
# the question (services & software 2017 net-sales = 1867, consolidated 2017
# net-sales = 6380, services & software 2018 net-sales = 2243).
# -----------------------------------------------------------------------------

SEGMENTS: List[Tuple[int, str, str]] = [
    # (segment_id, segment_name, category)
    (1, "products_and_systems_integration", "core_operations"),
    (2, "services_and_software", "core_operations"),
    (3, "consolidated", "summary"),  # represents company-wide totals
    (4, "cloud_solutions", "ancillary"),
    (5, "hardware_support", "ancillary"),
]

METRICS: List[Tuple[str, str]] = [
    ("NS", "Net Sales"),
    ("GP", "Gross Profit"),
    ("OP", "Operating Profit"),
]

# Explicitly specify the *essential* net-sales facts that must be exactly as in
# the scenario so that the answer is retrievable:
ESSENTIAL_NET_SALES = {
    # (segment_id, year) -> amount
    (2, 2017): 1867,  # services & software 2017
    (2, 2018): 2243,  # services & software 2018 (for completeness)
    (1, 2017): 4513,  # products & systems integration 2017 (needed to build consolidated)
    (1, 2018): 5100,  # products & systems integration 2018
}

# We will build a larger set of financial facts below, then overwrite the
# essential ones with the scenario-exact values so there is no mismatch.

def base_amount(segment_id: int, year: int) -> float:
    """Return a deterministic but synthetic base amount for a given segment & year."""
    # Simple deterministic formula so that numbers look reasonable but are
    # reproducible. The constants 3200 and 1750 are arbitrary.
    if segment_id == 1:  # products & systems integration
        return 3200 + (year - 2015) * 300  # grows ~300 per year
    if segment_id == 2:  # services & software
        return 1400 + (year - 2015) * 200  # grows ~200 per year
    if segment_id == 4:  # cloud solutions (ancillary, faster growth)
        return 100 + (year - 2015) * 80
    if segment_id == 5:  # hardware support (flat / slight decline)
        return 500 - (year - 2015) * 20
    # consolidated and other summary segments handled later
    return 0.0


def build_financial_rows() -> List[Tuple[int, str, int, float]]:
    """Generate financial rows for all segments / metrics / years."""
    rows: List[Tuple[int, str, int, float]] = []
    years = [2016, 2017, 2018, 2019]
    for seg_id, _, _ in SEGMENTS:
        if seg_id == 3:
            # We compute consolidated later after individual segments are done
            continue
        for year in years:
            net_sales = base_amount(seg_id, year)
            gross_profit = round(net_sales * 0.34, 2)  # arbitrary margin
            operating_profit = round(net_sales * 0.12, 2)
            rows.append((seg_id, "NS", year, net_sales))
            rows.append((seg_id, "GP", year, gross_profit))
            rows.append((seg_id, "OP", year, operating_profit))
    # Overwrite essential NS rows with scenario-exact numbers
    for (seg_id, yr), amt in ESSENTIAL_NET_SALES.items():
        rows.append((seg_id, "NS", yr, amt))  # duplicates will be resolved later
    # Now build consolidated (segment_id == 3). Consolidated NS is the sum of the
    # two core_operation segments (1 + 2). We intentionally ignore ancillary
    # segments to create a potential trap.
    for year in years:
        ns_seg1 = next((a for s, m, y, a in rows if s == 1 and m == "NS" and y == year), 0)
        ns_seg2 = next((a for s, m, y, a in rows if s == 2 and m == "NS" and y == year), 0)
        consolidated_ns = ns_seg1 + ns_seg2
        consolidated_gp = round(consolidated_ns * 0.35, 2)
        consolidated_op = round(consolidated_ns * 0.15, 2)
        rows.append((3, "NS", year, consolidated_ns))
        rows.append((3, "GP", year, consolidated_gp))
        rows.append((3, "OP", year, consolidated_op))
    # Remove any exact duplicates by converting to dict
    unique_dict = {}
    for seg, metric, yr, amt in rows:
        unique_dict[(seg, metric, yr)] = amt  # last write wins (ensures overrides)
    rows_dedup = [(s, m, y, a) for (s, m, y), a in unique_dict.items()]
    return rows_dedup


FINANCIAL_ROWS = build_financial_rows()

# -----------------------------------------------------------------------------
# DB creation routine
# -----------------------------------------------------------------------------

def create_database(db_path: str = DB_DEFAULT_PATH):
    # Re-create DB from scratch if it already exists
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys for referential integrity (although SQLite defaults to off)
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.executescript(
        """
        CREATE TABLE segments (
            segment_id   INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL,
            category     TEXT
        );

        CREATE TABLE metrics (
            metric_code TEXT PRIMARY KEY,
            description TEXT NOT NULL
        );

        CREATE TABLE financials (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id    INTEGER NOT NULL,
            metric_code   TEXT NOT NULL,
            year          INTEGER NOT NULL,
            amount_mn     REAL NOT NULL,
            UNIQUE(segment_id, metric_code, year),
            FOREIGN KEY(segment_id) REFERENCES segments(segment_id),
            FOREIGN KEY(metric_code) REFERENCES metrics(metric_code)
        );
        """
    )

    # Insert segments & metrics
    cur.executemany("INSERT INTO segments (segment_id, name, category) VALUES (?, ?, ?);", SEGMENTS)
    cur.executemany("INSERT INTO metrics (metric_code, description) VALUES (?, ?);", METRICS)

    # Insert financial rows
    cur.executemany(
        "INSERT INTO financials (segment_id, metric_code, year, amount_mn) VALUES (?, ?, ?, ?);",
        FINANCIAL_ROWS,
    )

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path to SQLite DB that will be created")
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database generated at '{args.output}'.")


if __name__ == "__main__":
    main()
