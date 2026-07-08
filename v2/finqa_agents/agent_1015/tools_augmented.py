import sqlite3
from typing import List, Optional, Dict

"""
A richer helper-API sitting on top of the augmented synthetic_finance.db.
Every callable in this file is a *tool* that an autonomous agent can invoke.
The tools intentionally break the information into smaller pieces so that
solving the task requires multiple hops.
"""

_DB_PATH = "synthetic_finance.db"  # default location; the test harness will generate it first

#############################
# Internal helper functions #
#############################

def _ro_connect(db_path: str = _DB_PATH):
    """Return a *read-only* sqlite connection."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

############################################
# 1. Audit catalogue exploration utilities #
############################################

def list_audits(jurisdiction: Optional[str] = None, settled_only: bool = False) -> List[Dict]:
    """Return a list of audits with basic metadata.

    Parameters
    ----------
    jurisdiction : str, optional
        If provided, only audits for that jurisdiction are returned.
    settled_only : bool, default False
        When True, only audits that have a non-NULL settled fiscal year are
        included.

    Returns
    -------
    List[Dict]
        Each dict has keys: audit_id, tax_year_start, tax_year_end,
        jurisdiction, description, settled_fy (may be None).
    """
    conn = _ro_connect()
    cur = conn.cursor()
    sql = "SELECT audit_id, tax_year_start, tax_year_end, jurisdiction, description, settled_fy FROM audits"
    clauses = []
    params = []
    if jurisdiction is not None:
        clauses.append("jurisdiction = ?")
        params.append(jurisdiction)
    if settled_only:
        clauses.append("settled_fy IS NOT NULL")
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY audit_id;"

    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return [
        dict(
            audit_id=row[0],
            tax_year_start=row[1],
            tax_year_end=row[2],
            jurisdiction=row[3],
            description=row[4],
            settled_fy=row[5],
        )
        for row in rows
    ]


def get_audit_metadata(audit_id: int) -> Optional[Dict]:
    """Fetch metadata for a specific audit (or None if it doesn't exist)."""
    conn = _ro_connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT audit_id, tax_year_start, tax_year_end, jurisdiction, description, settled_fy FROM audits WHERE audit_id = ?;",
        (audit_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return {
        "audit_id": row[0],
        "tax_year_start": row[1],
        "tax_year_end": row[2],
        "jurisdiction": row[3],
        "description": row[4],
        "settled_fy": row[5],
    }

#############################################################
# 2. FIN-48 reserve movement related granular information   #
#############################################################

def list_fin48_adjustments(audit_id: int, adjustment_type: Optional[str] = None) -> List[Dict]:
    """Return all FIN-48 reserve adjustment rows for a given audit.

    Parameters
    ----------
    audit_id : int
    adjustment_type : str, optional
        Filter by adjustment_type, e.g. 'release' or 'add'.
    """
    conn = _ro_connect()
    cur = conn.cursor()
    sql = (
        "SELECT id, adjustment_dt, adjustment_type, amount_thousand "
        "FROM fin48_reserve_adjustments WHERE audit_id = ?"
    )
    params = [audit_id]
    if adjustment_type is not None:
        sql += " AND adjustment_type = ?"
        params.append(adjustment_type)
    sql += " ORDER BY adjustment_dt;"
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return [
        dict(id=r[0], adjustment_dt=r[1], adjustment_type=r[2], amount_thousand=r[3])
        for r in rows
    ]


def calculate_total_fin48_release(audit_id: int) -> Optional[int]:
    """Sum *release* type adjustments for an audit and return the total (thousand $)."""
    rows = list_fin48_adjustments(audit_id, adjustment_type="release")
    if not rows:
        return None
    return sum(r["amount_thousand"] for r in rows)

############################################################
# 3. Interest accruals connected to a particular audit     #
############################################################

def list_interest_accruals(audit_id: int, interest_type: Optional[str] = None) -> List[Dict]:
    """Return granular interest accrual rows for an audit."""
    conn = _ro_connect()
    cur = conn.cursor()
    sql = (
        "SELECT id, accrual_dt, interest_type, amount_thousand "
        "FROM interest_accruals WHERE audit_id = ?"
    )
    params = [audit_id]
    if interest_type is not None:
        sql += " AND interest_type = ?"
        params.append(interest_type)
    sql += " ORDER BY accrual_dt;"
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return [
        dict(id=r[0], accrual_dt=r[1], interest_type=r[2], amount_thousand=r[3])
        for r in rows
    ]


def total_accrued_interest_for_audit(audit_id: int) -> Optional[int]:
    """Return the sum of *accrued_interest_related* rows for the audit."""
    rows = list_interest_accruals(audit_id, interest_type="accrued_interest_related")
    if not rows:
        return None
    return sum(r["amount_thousand"] for r in rows)

############################################################
# 4. Company-wide annual interest & penalty figures        #
############################################################

def get_net_interest_penalty_for_year(year: int) -> Optional[int]:
    """Return signed net interest / penalty for the fiscal year (thousand $)."""
    conn = _ro_connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT net_interest_penalty_thousand FROM year_interest_penalties WHERE fiscal_year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

########################################################
# 5. Miscellaneous (decoy but public) helper functions  #
########################################################

def get_tax_credit_carryforward(credit_type: str) -> Optional[int]:
    """Return the dollar amount of a specified tax credit carry-forward (thousand $)."""
    conn = _ro_connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousand FROM tax_credit_carryforwards WHERE credit_type = ?;",
        (credit_type,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# Notes for any human reader: tools above expose *everything* needed to compute
# the required answer, but they do so in a way that obliges an agent to:
#   1. Locate the correct audit via list_audits();
#   2. Derive its audit_id and settled fiscal year;
#   3. Pull FIN-48 releases (calculate_total_fin48_release);
#   4. Pull accrued interest (total_accrued_interest_for_audit);
#   5. Obtain company-wide benefit (get_net_interest_penalty_for_year);
#   6. Combine them.
# Other helpers (list_fin48_adjustments, list_interest_accruals, etc.) can act
# as distractors or step-stone utilities.
