import sqlite3
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Path to the SQLite database produced by `synthetic_db_generator_augmented.py`
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Helper – open the DB in *read-only* mode so that agents cannot damage it.
# ---------------------------------------------------------------------------

def _ro_conn(path: Optional[str] = None) -> sqlite3.Connection:
    p = path or DB_PATH
    return sqlite3.connect(f"file:{p}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#  TOOL 1 ─ Discover which high-level financial metrics exist
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return an alphabetically sorted list of the *names* of all metrics that
    are present in the synthetic data-warehouse.  Example::

        >>> list_available_metrics()
        ['adjusted ebitda', 'gross profit', 'net sales', 'operating income',
         'segment income']
    """
    with _ro_conn() as con:
        cur = con.execute("SELECT name FROM metric_dim ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
#  TOOL 2 ─ Resolve a metric *name* to its internal **metric_id**
# ---------------------------------------------------------------------------

def get_metric_id(metric_name: str) -> int:
    """Translate a human-readable *metric_name* into the surrogate
    **metric_id** used inside the warehouse.  Raises a *ValueError* if the
    metric cannot be found.  An agent will typically call this first and pass
    the resulting id to the value-retrieval tools.
    """
    name = metric_name.lower().strip()
    with _ro_conn() as con:
        cur = con.execute("SELECT metric_id FROM metric_dim WHERE name = ?;", (name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' does not exist in the database.")
    return row[0]


# ---------------------------------------------------------------------------
#  TOOL 3 ─ Obtain *company-wide* amounts for a metric/year (segment_id IS NULL)
# ---------------------------------------------------------------------------

def get_company_metric_value(metric_id: int, fiscal_year: int) -> float:
    """Return the *amount_mil* (in millions) for a company-wide metric given its
    **metric_id** and *fiscal_year*.

    NOTE: Values that are broken down by business segment are ignored by this
    function – it exclusively fetches the aggregate number where *segment_id*
    is NULL.
    """
    with _ro_conn() as con:
        cur = con.execute(
            """
            SELECT f.amount_mil
              FROM financial_fact   AS f
              JOIN fiscal_year_dim  AS y  ON y.year_id = f.year_id
             WHERE f.metric_id     = ?
               AND y.fiscal_year   = ?
               AND f.segment_id IS NULL;
            """,
            (metric_id, fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No company-wide value for metric_id={metric_id} in fiscal_year={fiscal_year}."
        )
    return row[0]


# ---------------------------------------------------------------------------
#  TOOL 4 (distractor) ─ Segment-level breakdown – *not required* for the task
# ---------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return all business segment names available in the data-warehouse."""
    with _ro_conn() as con:
        cur = con.execute("SELECT name FROM business_segment_dim ORDER BY name;")
        return [r[0] for r in cur.fetchall()]


def get_segment_metric_value(metric_id: int, fiscal_year: int, segment_name: str) -> float:
    """Return the amount (in millions) for a metric/year limited to a specific
    *business segment*.  This is a *distractor* tool – it is **not** required
    to answer the benchmark question but exists to increase the action space.
    """
    with _ro_conn() as con:
        cur = con.execute("SELECT segment_id FROM business_segment_dim WHERE name = ?;", (segment_name.lower(),))
        seg = cur.fetchone()
        if seg is None:
            raise ValueError(f"Unknown business segment '{segment_name}'.")
        seg_id = seg[0]

        cur = con.execute(
            """
            SELECT f.amount_mil
              FROM financial_fact  AS f
              JOIN fiscal_year_dim AS y ON y.year_id = f.year_id
             WHERE f.metric_id   = ?
               AND y.fiscal_year = ?
               AND f.segment_id  = ?;
            """,
            (metric_id, fiscal_year, seg_id),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"No value for metric_id={metric_id}, year={fiscal_year}, segment='{segment_name}'."
        )
    return row[0]


# ---------------------------------------------------------------------------
#  TOOL 5 ─ Generic % change helper identical to the basic env version
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float, precision: int = 2) -> str:
    """Return formatted percentage change string (e.g. '4.84%')."""
    if old_value == 0:
        raise ZeroDivisionError("old_value must not be zero when computing percentage change.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{pct:.{precision}f}%"