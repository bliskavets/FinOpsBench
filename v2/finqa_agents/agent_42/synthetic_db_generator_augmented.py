import argparse
import random
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py

Creates a richer SQLite database than the minimal version used in the
baseline solution.  The schema now distinguishes between companies,
revenue *components* (e.g. “Variable-Interest Entities (VIEs)”, “Retail
Banking”) and the annual revenues attributable to every component for
several large U.S. banks.  In addition, a separate table stores the
company-level *total* revenue so that retrieving the two quantities
needed to compute a revenue share requires multiple joins (or multiple
specialised tools).

The concrete values for J.P. Morgan Chase for fiscal year 2003 mirror
the numbers mentioned in the scenario text so that the final answer
remains 7.5 %.  All other figures are randomly generated but internally
consistent (component revenues sum up to totals) in order to make the
database less trivial and to add distractors.
"""

# ---------------------------------------------------------------------------
# Data to be inserted
# ---------------------------------------------------------------------------

COMPANIES = [
    (1, "JPMorgan Chase & Co."),
    (2, "Citigroup Inc."),
    (3, "Bank of America Corp."),
]

COMPONENTS = [
    (1, "Variable-Interest Entities (VIEs)", "SPE-related"),
    (2, "Special Purpose Entities (SPEs)", "SPE-related"),
    (3, "Derivatives & Trading", "Markets"),
    (4, "Retail Banking", "Consumer"),
    (5, "Corporate & Investment Banking", "CIB"),
]

# Ground-truth numbers for JPM 2003
GROUND_TRUTH = {
    "company_id": 1,
    "year": 2003,
    "vie_component_id": 1,
    "vie_revenue": 79.0,      # in millions USD
    "total_revenue": 1_058.0  # in millions USD
}

# Years to populate
YEARS = list(range(2000, 2006))


def generate_random_component_breakdown(total: float, fixed_portion: dict | None = None) -> dict[int, float]:
    """Return a dict {component_id: revenue} that sums to *total*.

    `fixed_portion` allows the caller to pin certain component numbers to
    pre-defined values (for example the VIE revenue for JPM 2003).  The
    remaining amount is split randomly across the other components.
    """
    remaining_components = [c[0] for c in COMPONENTS]
    fixed_portion = fixed_portion or {}
    for comp_id in fixed_portion:
        remaining_components.remove(comp_id)

    remaining_total = total - sum(fixed_portion.values())
    # Guard against rounding errors / pathological input
    remaining_total = max(0.0, remaining_total)

    # Draw random positive weights and normalise them so that they sum to 1
    weights = [random.random() for _ in remaining_components]
    s = sum(weights)
    shares = [w / s for w in weights]

    breakdown = fixed_portion.copy()
    for comp_id, share in zip(remaining_components, shares):
        breakdown[comp_id] = round(remaining_total * share, 2)
    return breakdown


# ---------------------------------------------------------------------------
# SQLite schema creation helpers
# ---------------------------------------------------------------------------

SCHEMA_STATEMENTS = [
    "DROP TABLE IF EXISTS companies;",
    "DROP TABLE IF EXISTS revenue_components;",
    "DROP TABLE IF EXISTS component_revenue;",
    "DROP TABLE IF EXISTS year_total_revenue;",

    """
    CREATE TABLE companies (
        company_id   INTEGER PRIMARY KEY,
        name         TEXT NOT NULL UNIQUE
    );
    """,

    """
    CREATE TABLE revenue_components (
        component_id   INTEGER PRIMARY KEY,
        name           TEXT NOT NULL UNIQUE,
        category       TEXT
    );
    """,

    """
    CREATE TABLE component_revenue (
        company_id     INTEGER,
        component_id   INTEGER,
        year           INTEGER,
        revenue_mm     REAL,
        PRIMARY KEY (company_id, component_id, year),
        FOREIGN KEY (company_id)    REFERENCES companies(company_id),
        FOREIGN KEY (component_id)  REFERENCES revenue_components(component_id)
    );
    """,

    """
    CREATE TABLE year_total_revenue (
        company_id     INTEGER,
        year           INTEGER,
        total_revenue_mm REAL,
        PRIMARY KEY (company_id, year),
        FOREIGN KEY (company_id) REFERENCES companies(company_id)
    );
    """,
]


# ---------------------------------------------------------------------------
# Main build logic
# ---------------------------------------------------------------------------

def build_db(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # start from scratch

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    for stmt in SCHEMA_STATEMENTS:
        cur.execute(stmt)

    # ------------------------------------------------------------------
    # Insert static reference data (companies & components)
    # ------------------------------------------------------------------
    cur.executemany("INSERT INTO companies VALUES (?, ?);", COMPANIES)
    cur.executemany("INSERT INTO revenue_components VALUES (?, ?, ?);", COMPONENTS)

    # ------------------------------------------------------------------
    # Insert annual totals and component breakdowns
    # ------------------------------------------------------------------
    rng = random.Random(42)  # deterministic noise

    for company_id, _ in COMPANIES:
        for year in YEARS:
            if company_id == GROUND_TRUTH["company_id"] and year == GROUND_TRUTH["year"]:
                total = GROUND_TRUTH["total_revenue"]
                fixed = {GROUND_TRUTH["vie_component_id"]: GROUND_TRUTH["vie_revenue"]}
            else:
                # Generate a plausible total revenue between 900 and 1_500 million
                total = rng.uniform(900.0, 1_500.0)
                fixed = {}

            # Persist total revenue
            cur.execute(
                "INSERT INTO year_total_revenue (company_id, year, total_revenue_mm) VALUES (?, ?, ?);",
                (company_id, year, round(total, 2)),
            )

            # Build component-level revenues that add up to *total*
            breakdown = generate_random_component_breakdown(total, fixed_portion=fixed)
            for comp_id, revenue in breakdown.items():
                cur.execute(
                    """
                    INSERT INTO component_revenue (company_id, component_id, year, revenue_mm)
                    VALUES (?, ?, ?, ?);
                    """,
                    (company_id, comp_id, year, revenue),
                )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
