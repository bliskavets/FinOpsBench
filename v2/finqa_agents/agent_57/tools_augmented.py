import sqlite3
from typing import List, Optional

"""
Tools – Augmented version
=========================
The database produced by `synthetic_db_generator_augmented.py` is a richer,
more relational schema than the simple one used previously.  Below we expose
business-oriented helper functions ("tools") that allow an agent to retrieve
information **only** through narrowly-scoped, semantically-named calls.

Some tools are essential to compute the requested percentage about operating
leases; others are intentionally irrelevant or only partially helpful so that
an agent must reason about which sequence of calls leads to the correct
solution.
"""

_DB_PATH = "synthetic_finance.db"  # default location expected by the harness

###############################################################################
#                              INTERNAL HELPERS                               #
###############################################################################

def _ro_connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open the sqlite database in read-only mode (URI style)."""
    path = db_path or _DB_PATH
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def _get_single_value(cur: sqlite3.Cursor):
    row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data point not found in database")
    return float(row[0])

###############################################################################
#                              CORE / USEFUL TOOLS                            #
###############################################################################

def list_payment_buckets(reporting_year: int, short_term_only: bool = False) -> List[str]:
    """
    Return a list of bucket *labels* (e.g. "2017", "2018", "Later Years") that
    exist for *operating* leases in the given reporting year.

    short_term_only=True restricts the output to buckets flagged as
    short-term (<= 12 months) in the schema ("2017" for the 2016 disclosure).
    """
    with _ro_connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT pb.label
              FROM lease_payment_obligations lpo
              JOIN payment_buckets        pb  ON pb.id          = lpo.bucket_id
              JOIN reporting_periods      rp  ON rp.id          = lpo.reporting_period_id
              JOIN lease_types            lt  ON lt.id          = lpo.lease_type_id
             WHERE rp.fiscal_year = ?
               AND lt.name        = 'operating'
               AND (? = 0 OR pb.short_term_flag = 1)
          GROUP BY pb.label, pb.bucket_sequence
          ORDER BY pb.bucket_sequence
            """,
            (reporting_year, 1 if short_term_only else 0),
        )
        return [row[0] for row in cur.fetchall()]


def get_operating_lease_amount(reporting_year: int, bucket_label: str) -> float:
    """Return the operating-lease obligation (millions USD) for the bucket."""
    with _ro_connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
              FROM lease_payment_obligations lpo
              JOIN lease_types       lt ON lt.id = lpo.lease_type_id
              JOIN reporting_periods rp ON rp.id = lpo.reporting_period_id
              JOIN payment_buckets   pb ON pb.id = lpo.bucket_id
             WHERE rp.fiscal_year = ?
               AND lt.name        = 'operating'
               AND pb.label       = ?
            """,
            (reporting_year, bucket_label),
        )
        return _get_single_value(cur)


def get_total_operating_lease_amount(reporting_year: int) -> float:
    """Return the *total* future minimum operating-lease payments."""
    return get_operating_lease_amount(reporting_year, "Total")

###############################################################################
#                    SUPPLEMENTARY / DISTRACTION TOOLS                       #
###############################################################################

def get_capital_lease_amount(reporting_year: int, bucket_label: str) -> float:
    """Return the capital-lease obligation for the bucket (millions USD)."""
    with _ro_connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
              FROM lease_payment_obligations lpo
              JOIN lease_types       lt ON lt.id = lpo.lease_type_id
              JOIN reporting_periods rp ON rp.id = lpo.reporting_period_id
              JOIN payment_buckets   pb ON pb.id = lpo.bucket_id
             WHERE rp.fiscal_year = ?
               AND lt.name        = 'capital'
               AND pb.label       = ?
            """,
            (reporting_year, bucket_label),
        )
        return _get_single_value(cur)


def list_subsidiaries() -> List[str]:
    """Return the names of subsidiaries (noise – not required for the answer)."""
    with _ro_connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM subsidiaries ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_claims_liability_range(subsidiary_name: str):
    """Return the low/high liability estimate for a subsidiary (noise tool)."""
    with _ro_connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cl.estimated_range_low, cl.estimated_range_high
              FROM claims_liabilities cl
              JOIN subsidiaries      s ON s.id = cl.subsidiary_id
             WHERE s.name = ?
             LIMIT 1
            """,
            (subsidiary_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Subsidiary not found or no claims recorded")
        return tuple(row)

###############################################################################
#                               PUBLIC EXPORTS                               #
###############################################################################

__all__ = [
    # Core tools needed to answer the question
    "list_payment_buckets",
    "get_operating_lease_amount",
    "get_total_operating_lease_amount",
    # Supplementary / distracting tools
    "get_capital_lease_amount",
    "list_subsidiaries",
    "get_claims_liability_range",
]
