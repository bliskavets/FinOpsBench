import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
This _augmented_ generator builds a significantly more complex SQLite database
intended to make the retrieval path longer (and therefore harder for an agent)
while **still** keeping the information required to solve the task.

Schema
------
company (
    company_id      INTEGER PRIMARY KEY,
    name            TEXT UNIQUE
)

metric (
    metric_id       INTEGER PRIMARY KEY,
    code            TEXT UNIQUE,      -- e.g. "NET_REV", "GROSS_REV", ...
    description     TEXT
)

financials (
    company_id      INTEGER,          -- FK → company.company_id
    year            INTEGER,
    metric_id       INTEGER,          -- FK → metric.metric_id
    amount_million  REAL,
    PRIMARY KEY (company_id, year, metric_id),
    FOREIGN KEY (company_id) REFERENCES company(company_id),
    FOREIGN KEY (metric_id)  REFERENCES metric(metric_id)
)

Only **one** row is strictly required to answer the question – Entergy Louisiana
net-revenue for 2007 & 2008 – but we inject a *large* amount of decoy data to
force the agent into a multi-hop reasoning chain (select company → select
metric → fetch value for two different years → compute percentage change).
"""

# ---------------------------------------------------------------------------
# Helper data ----------------------------------------------------------------
# ---------------------------------------------------------------------------
_MAIN_COMPANY = "Entergy Louisiana"
_METRIC_CODES: List[Tuple[str, str]] = [
    ("NET_REV", "Net revenue in millions of USD"),
    ("GROSS_REV", "Gross revenue in millions of USD"),
    ("OPER_INC", "Operating income in millions of USD"),
]

_OTHER_COMPANIES = [
    "Duke Energy",
    "Southern Co",
    "NextEra Energy",
    "Exelon Corp",
    "Dominion Energy",
]

_RANDOM_YEARS = list(range(2005, 2011))  # 2005-2010 inclusive

# Ground-truth rows we must keep ------------------------------------------------
_GT_ROWS = {
    # (company, year, metric_code): amount_million
    (_MAIN_COMPANY, 2007, "NET_REV"): 991.1,
    (_MAIN_COMPANY, 2008, "NET_REV"): 959.2,
}


# ---------------------------------------------------------------------------
# Database builder ------------------------------------------------------------
# ---------------------------------------------------------------------------

def _rand_amount() -> float:
    """Return a random but plausible amount in millions."""
    # 500 – 2,500 million range
    return round(random.uniform(500.0, 2500.0), 1)


def build_db(db_path: Path) -> None:
    """Create (overwrite) an SQLite database at `db_path`."""
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop any pre-existing objects
        cur.executescript(
            """
            DROP TABLE IF EXISTS financials;
            DROP TABLE IF EXISTS metric;
            DROP TABLE IF EXISTS company;
            """
        )

        # 1. Create tables -----------------------------------------------------------------
        cur.executescript(
            """
            CREATE TABLE company (
                company_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT UNIQUE
            );

            CREATE TABLE metric (
                metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                code        TEXT UNIQUE,
                description TEXT
            );

            CREATE TABLE financials (
                company_id      INTEGER,
                year            INTEGER,
                metric_id       INTEGER,
                amount_million  REAL,
                PRIMARY KEY (company_id, year, metric_id),
                FOREIGN KEY (company_id) REFERENCES company(company_id),
                FOREIGN KEY (metric_id)  REFERENCES metric(metric_id)
            );
            """
        )

        # 2. Populate company table ----------------------------------------------------------
        companies = [_MAIN_COMPANY] + _OTHER_COMPANIES
        cur.executemany("INSERT INTO company (name) VALUES (?);", [(c,) for c in companies])

        # 3. Populate metric table -----------------------------------------------------------
        cur.executemany(
            "INSERT INTO metric (code, description) VALUES (?, ?);",
            _METRIC_CODES,
        )

        # Build helper look-ups
        cur.execute("SELECT company_id, name FROM company;")
        company_lut = {name: cid for cid, name in cur.fetchall()}

        cur.execute("SELECT metric_id, code FROM metric;")
        metric_lut = {code: mid for mid, code in cur.fetchall()}

        # 4. Insert ground-truth rows first ---------------------------------------------------
        gt_rows_sql = []
        for (comp, yr, mcode), amt in _GT_ROWS.items():
            gt_rows_sql.append(
                (company_lut[comp], yr, metric_lut[mcode], amt)
            )
        cur.executemany(
            "INSERT INTO financials (company_id, year, metric_id, amount_million) VALUES (?, ?, ?, ?);",
            gt_rows_sql,
        )

        # 5. Generate lots of noise -----------------------------------------------------------
        all_company_ids = list(company_lut.values())
        all_metric_ids = list(metric_lut.values())

        noise_rows = []
        for cid in all_company_ids:
            for yr in _RANDOM_YEARS:
                for mid in all_metric_ids:
                    # Skip if this is one of the GT rows we already inserted
                    comp_name = next(k for k, v in company_lut.items() if v == cid)
                    mcode = next(k for k, v in metric_lut.items() if v == mid)
                    if (comp_name, yr, mcode) in _GT_ROWS:
                        continue
                    noise_rows.append((cid, yr, mid, _rand_amount()))

        # Shuffle to avoid any ordering clues
        random.shuffle(noise_rows)
        cur.executemany(
            "INSERT INTO financials (company_id, year, metric_id, amount_million) VALUES (?, ?, ?, ?);",
            noise_rows,
        )

        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic financial DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    # Make generation deterministic-ish for reproducibility
    random.seed(42)

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
