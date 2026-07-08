"""tools_augmented.py – Augmented tool-layer for the synthetic finance DB

Provides a richer surface of *semantic* functions that an LLM agent can call
via the smolagents wrapper declared in `agent.py`.

Primary path to solve the official task (net-income question):
1.  get_metric_value("diluted_eps", 2008)
2.  get_share_count("common", 2008, "diluted")
3.  Compute |eps| × shares ⇒ net income (millions)

Several *decoy* helper functions are also exported so that imports inside
`agent.py` succeed.  They return deterministic, harmless values – they are **not
needed** for the optimal reasoning path.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

###############################################################################
# Internal helpers                                                            #
###############################################################################
_DEFAULT_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _ro_conn(db_path: Path | str = _DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a **read-only** SQLite connection to *db_path*."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

###############################################################################
# Core financial-metric tools (required for the correct plan)                 #
###############################################################################


def list_available_metrics() -> List[str]:
    """Return all metric names known to the DB (ordered alphabetically)."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_name FROM metric_definitions ORDER BY metric_name")
        return [r[0] for r in cur.fetchall()]


def get_metric_value(metric_name: str, year: int) -> float:
    """Fetch the *metric_name* value for a given fiscal *year*."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT mv.value
              FROM metric_values   mv
              JOIN metric_definitions md ON md.metric_id = mv.metric_id
             WHERE md.metric_name = ?
               AND mv.fiscal_year = ?
            """,
            (metric_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No value for metric '{metric_name}' in year {year}.")
        return float(row[0])


def list_share_classes() -> List[str]:
    """Return available share-class names (e.g., ["common", "preferred"])."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT class_name FROM share_classes ORDER BY share_class_id")
        return [r[0] for r in cur.fetchall()]


def get_share_count(class_name: str, year: int, share_type: str = "basic") -> float:
    """Return share count (millions) for *class_name*/ *year*/ *share_type*."""
    share_type = share_type.lower()
    if share_type not in {"basic", "diluted"}:
        raise ValueError("share_type must be 'basic' or 'diluted'.")

    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT sc.count_mil
              FROM share_counts sc
              JOIN share_classes scls ON scls.share_class_id = sc.share_class_id
             WHERE scls.class_name = ?
               AND sc.fiscal_year  = ?
               AND sc.share_type   = ?
            """,
            (class_name, year, share_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No share count for class '{class_name}', year {year}, type '{share_type}'."
            )
        return float(row[0])

###############################################################################
# Extra / decoy tools (referenced by agent.py but irrelevant to the answer)   #
###############################################################################

# --- LIBOR-sensitivity toys --------------------------------------------------


def get_standard_sensitivity_libor_shift() -> int:
    """Return the LIBOR shift (basis-points) the company uses in sensitivity(±).
    Historically 100 bp – keep constant so agents get deterministic value."""
    return 100  # basis points


def get_annual_interest_expense_impact(year: int, shift_bp: int) -> float:
    """Return a *fake* change in interest expense (millions) for demonstration.

    We fabricate a simple linear model: every 1 bp moves interest expense by
    0.02 % of the company's total debt (assume USD 12 000 M constant debt).
    → Δexpense = debt × 0.0002 × shift_bp
    (units end up in millions)."""
    total_debt_mil = 12_000.0  # fictional constant debt (millions)
    delta = total_debt_mil * 0.000002 * shift_bp  # 0.02 % per bp
    # make figure slightly year-dependent (noise only)
    year_adjust = 1.0 + 0.01 * (year - 2006)
    return round(delta * year_adjust, 2)


def convert_millions_to_ten_thousand_units(amount_millions: float) -> int:
    """Convert millions USD → units of ten-thousand USD (×100)."""
    return int(round(amount_millions * 100))


def list_libor_shift_narratives() -> Dict[int, str]:
    """Return canned narratives for ±100 bp moves (decoy)."""
    return {
        -100: "A 100-basis-point decline in 3-month LIBOR would *reduce* interest expense by approximately X million.",
        100: "A 100-basis-point increase in 3-month LIBOR would *increase* interest expense by approximately Y million.",
    }

# --- FX forward contract noise ----------------------------------------------

_FX_CURRENCIES = ["USD", "EUR", "JPY", "GBP"]


def list_fx_currencies() -> List[str]:
    """Return a list of ISO currency codes used in our dummy FX table."""
    return list(_FX_CURRENCIES)


def get_fx_forward_contracts_for_currency(currency_code: str) -> List[Dict[str, Any]]:
    """Return fabricated FX-forward contracts for *currency_code* (decoy)."""
    if currency_code not in _FX_CURRENCIES:
        raise ValueError("Unsupported currency code.")
    # Generate 2 dummy contracts
    contracts = []
    for i in range(2):
        contracts.append(
            {
                "contract_id": f"{currency_code}-{i+1}",
                "notional_usd": 50.0 * (i + 1),
                "settlement_date": f"20{24+i}-12-31",
                "fair_value_usd": (-1) ** i * 0.3 * (i + 1),
            }
        )
    return contracts

###############################################################################
# Self-test (executed only when run *directly*, not on import)                #
###############################################################################

if __name__ == "__main__":
    # Ensure the DB exists – if not, attempt to build it via the generator.
    if not _DEFAULT_DB_PATH.exists():
        try:
            from synthetic_db_generator_augmented import build_schema  # type: ignore

            import sqlite3

            conn = sqlite3.connect(str(_DEFAULT_DB_PATH))
            build_schema(conn)
            conn.close()
            print("[tools_augmented] Synthetic DB created for self-test.")
        except Exception as exc:  # pragma: no cover – dev aid only
            raise RuntimeError("Failed to auto-generate the synthetic DB for self-test") from exc

    # Simple sanity test of the critical path
    YEAR = 2008
    eps = get_metric_value("diluted_eps", YEAR)
    shares = get_share_count("common", YEAR, "diluted")
    net_income = abs(eps) * shares
    print(f"{YEAR}: EPS={eps}, shares={shares}M → net income ≈ {net_income:.1f}M")
