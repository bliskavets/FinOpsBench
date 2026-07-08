import sqlite3
import os
from typing import Optional

DB_PATH = os.getenv("SYNTHETIC_DB", "synthetic_finance.db")

def _fetch_pro_forma(metric: str) -> Optional[float]:
    """Internal helper (NOT exposed as a tool).

    Looks up *metric* in the financial_statement table and returns the
    pro-forma value.  Returns None if the metric is not present.
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. Did you run the generator?"
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT pro_forma FROM financial_statement WHERE metric = ?;", (metric.lower(),)
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# TOOLS – these functions constitute the public interface the agent can call.
# ---------------------------------------------------------------------------

def get_pro_forma_assets() -> float:
    """Return the pro-forma value of total assets (in billions of USD).

    The value is retrieved from the synthetic finance database and
    corresponds to the “Assets” row, pro-forma column, of the scenario’s
    consolidated statement.
    """
    value = _fetch_pro_forma("assets")
    if value is None:
        raise RuntimeError("Assets information is not available in the database")
    return value


def get_pro_forma_liabilities() -> float:
    """Return the pro-forma value of total liabilities (in billions of USD).

    The value is retrieved from the synthetic finance database and
    corresponds to the “Liabilities” row, pro-forma column, of the
    scenario’s consolidated statement.
    """
    value = _fetch_pro_forma("liabilities")
    if value is None:
        raise RuntimeError("Liabilities information is not available in the database")
    return value


def calculate_equity(assets: float, liabilities: float) -> float:
    """Compute shareholders’ equity (in billions) given assets and liabilities.

    Equity is determined as Assets minus Liabilities.  The caller is
    expected to pass the numbers previously obtained from the database.
    """
    return assets - liabilities