import argparse
import sqlite3
from typing import Optional

from tools_augmented import (
    get_company_id_by_legal_name,
    get_metric_id,
    get_financial_amount_thousand,
    convert_thousand_to_million,
    calculate_growth_rate,
    DB_PATH,
)

# ---------------------------------------------------------------------------
# Constants describing the task
# ---------------------------------------------------------------------------

COMPANY_LEGAL_NAME = "Entergy New Orleans, Inc."
METRIC_NAME = "net revenue"
PREVIOUS_YEAR = 2015
CURRENT_YEAR = 2016

# ---------------------------------------------------------------------------
# Robust helpers (fall-back to cope with the two alternative company schemas)
# ---------------------------------------------------------------------------

def _robust_company_lookup(legal_name: str) -> Optional[int]:
    """Return company_id regardless of which schema version is present.

    The *basic* DB (step-2 generator) uses a column pair `(id, name)` while the
    *augmented* DB (step-5 generator) uses `(company_id, legal_name)`.  We try
    the canonical query first and progressively fall back until we find a hit.
    """
    cid = get_company_id_by_legal_name(legal_name)
    if cid is not None:
        return cid

    # --- fall-back path ---------------------------------------------------
    with sqlite3.connect(DB_PATH) as conn:
        candidates = [
            ("company_id", "name"),      # augmented id col with basic name col
            ("id", "legal_name"),        # basic id col with augmented name col
            ("id", "name"),             # fully basic schema
        ]
        for id_col, name_col in candidates:
            try:
                row = conn.execute(
                    f"SELECT {id_col} FROM companies WHERE {name_col} = ?",
                    (legal_name,),
                ).fetchone()
                if row:
                    return row[0]
            except sqlite3.OperationalError:
                # Column does not exist in this schema – try next combo.
                continue
    return None


def _fetch_metric_millions(company_id: int, year: int, metric_id: int) -> float:
    """Retrieve amount for (company, year, metric) in *millions* USD."""
    amount_thousand = get_financial_amount_thousand(company_id, year, metric_id)
    if amount_thousand is None:
        raise KeyError(
            f"Missing financial fact: company_id={company_id}, year={year}, metric_id={metric_id}"
        )
    return convert_thousand_to_million(amount_thousand)

# ---------------------------------------------------------------------------
# Main deterministic solution – mirrors the reasoning chain an agent should do
# ---------------------------------------------------------------------------

def main(output_path: str):
    # 1️⃣  Resolve company and metric → internal surrogate keys
    company_id = _robust_company_lookup(COMPANY_LEGAL_NAME)
    if company_id is None:
        raise ValueError(f"Company not found in database: {COMPANY_LEGAL_NAME}")

    metric_id = get_metric_id(METRIC_NAME)
    if metric_id is None:
        # Metric table might carry plain text in the basic DB; fallback by name
        metric_id = None
        with sqlite3.connect(DB_PATH) as conn:
            row = conn.execute(
                "SELECT metric_id FROM dim_metrics WHERE metric_name = ?",
                (METRIC_NAME,),
            ).fetchone()
            if row:
                metric_id = row[0]
        if metric_id is None:
            raise ValueError(f"Metric not found: {METRIC_NAME}")

    # 2️⃣  Pull the monetary amounts (convert thousands → millions)
    prev_millions = _fetch_metric_millions(company_id, PREVIOUS_YEAR, metric_id)
    curr_millions = _fetch_metric_millions(company_id, CURRENT_YEAR, metric_id)

    # 3️⃣  Compute YoY growth rate
    answer = calculate_growth_rate(prev_millions, curr_millions, precision=1)

    # 4️⃣  Persist so the grading harness can read it
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute Entergy New Orleans' 2016 net-revenue growth rate using robust augmented plan."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    main(args.output)
