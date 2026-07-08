import sqlite3
from typing import List, Dict

"""
Augmented toolset that works against the *augmented* synthetic database
(`synthetic_finance.db`).  The schema was created by
``synthetic_db_generator_augmented.py`` and consists of multiple
companies, several lease agreements per company, and a breakdown of
lease-payment components.

The public API below purposefully exposes information in granular steps
so that answering the target question requires multiple tool calls
(e.g. identify the correct company, then the lease, then fetch the two
relevant monetary amounts and finally calculate the percentage).

Direct SQL access is **not** exposed; every helper that hits the DB is
kept private.  Agents must use the curated functions only.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers – NOT visible to the agent                                 #
###############################################################################

def _get_conn_cursor():
    conn = sqlite3.connect(DB_PATH)
    return conn, conn.cursor()


def _fetchone(query: str, params=()):
    conn, cur = _get_conn_cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetchall(query: str, params=()):
    conn, cur = _get_conn_cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _get_company_id(company_name: str) -> int:
    row = _fetchone(
        "SELECT id FROM companies WHERE name = ?;",
        (company_name,),
    )
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return row[0]


def _get_lease_id(company_id: int, asset_name: str) -> int:
    row = _fetchone(
        "SELECT id FROM lease_agreements WHERE company_id = ? AND asset_name = ?;",
        (company_id, asset_name),
    )
    if row is None:
        raise ValueError(
            f"Lease with asset '{asset_name}' for company_id={company_id} not found."
        )
    return row[0]

###############################################################################
# Public tools – THESE are the functions the agent can call                   #
###############################################################################

def list_company_names() -> List[str]:
    """Return a list with the *names* of all companies present in the
    database.  An agent can inspect this list to discover available
    companies before drilling down further.
    """
    rows = _fetchall("SELECT name FROM companies ORDER BY name;")
    return [name for (name,) in rows]


def list_company_leases(company_name: str) -> List[str]:
    """Given a *company_name*, return a list of *asset_name*s (leases)
    associated with that company.
    """
    company_id = _get_company_id(company_name)
    rows = _fetchall(
        "SELECT asset_name FROM lease_agreements WHERE company_id = ? ORDER BY asset_name;",
        (company_id,),
    )
    return [asset for (asset,) in rows]


def get_lease_total_future_payments(company_name: str, asset_name: str) -> int:
    """Return the *total* future minimum lease payments (in thousands of
    dollars) for the specified lease (*asset_name*) owned by
    *company_name*.
    """
    company_id = _get_company_id(company_name)
    lease_id = _get_lease_id(company_id, asset_name)

    row = _fetchone(
        "SELECT total_amount_thousands FROM lease_payment_totals WHERE lease_id = ?;",
        (lease_id,),
    )
    if row is None:
        raise ValueError("Total payment information not found for the given lease.")
    return row[0]


def get_lease_component_amount(
    company_name: str, asset_name: str, component_type: str
) -> int:
    """Return the *amount_thousands* for the requested *component_type*
    (e.g. "interest", "principal") of the specified lease.
    """
    component_type = component_type.lower()
    company_id = _get_company_id(company_name)
    lease_id = _get_lease_id(company_id, asset_name)

    row = _fetchone(
        """
        SELECT amount_thousands
        FROM lease_payment_components
        WHERE lease_id = ? AND LOWER(component_type) = ?;
        """,
        (lease_id, component_type),
    )
    if row is None:
        raise ValueError(
            f"Component '{component_type}' not found for lease '{asset_name}' of company '{company_name}'."
        )
    return row[0]


def get_annual_lease_payment_schedule(company_name: str, asset_name: str) -> List[Dict]:
    """Return the granular *annual_lease_payments* rows for the given
    lease as a list of dictionaries having keys: *year_label* and
    *amount_thousands*.  This tool is included chiefly as a distractor –
    the annual information is not needed to compute the requested
    percentage, but an agent MAY decide to inspect it.
    """
    company_id = _get_company_id(company_name)
    lease_id = _get_lease_id(company_id, asset_name)

    rows = _fetchall(
        "SELECT year_label, amount_thousands FROM annual_lease_payments WHERE lease_id = ? ORDER BY rowid;",
        (lease_id,),
    )
    return [
        {"year_label": year, "amount_thousands": amt} for year, amt in rows
    ]

###############################################################################
# Convenience function (optional)                                             #
###############################################################################

def calculate_interest_percentage(company_name: str, asset_name: str) -> float:
    """Return the *percentage* of future minimum lease payments that
    represent interest for the specified lease.  This wraps two other
    tool calls, so an agent could invoke it directly OR reproduce its
    logic step-by-step.
    """
    total = get_lease_total_future_payments(company_name, asset_name)
    interest = get_lease_component_amount(company_name, asset_name, "interest")
    return (interest / total) * 100
