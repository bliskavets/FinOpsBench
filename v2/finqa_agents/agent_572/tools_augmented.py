import sqlite3
from typing import List, Tuple, Optional

"""
Augmented set of tools that operate on the relational schema produced by
`synthetic_db_generator_augmented.py`.
Each public function below is wrapped with a detailed doc-string so that a
language-model agent understands its purpose without needing to read the
implementation details.

DB schema recap (simplified):
    years(year_id, calendar_year)
    units(unit_id, unit_name, to_million_mult)
    metrics(metric_id, name, category)
    metric_facts(metric_id, year_id, value, unit_id)
    metric_deltas(from_year_id, to_year_id, metric_id, delta_value, unit_id)

NOTE ▸  No tool exposes raw SQL.  Instead, each exposes a narrowly-scoped
         query that can be chained with others to obtain the final answer.
"""

DB_PATH = "synthetic_finance.db"  # default location used by the generator

# ---------------------------------------------------------------------------
# Internal helper(s) – NOT exposed to the agent
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Run a SQL query and return a single row. Raise when no row found."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for supplied parameters: %s" % (params,))
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _get_year_id(calendar_year: int) -> int:
    year_id, = _fetch_one("SELECT year_id FROM years WHERE calendar_year=?;", (calendar_year,))
    return year_id

# ---------------------------------------------------------------------------
# PUBLIC TOOLS – available to the agent
# ---------------------------------------------------------------------------

def list_all_metrics() -> List[str]:
    """Return a list of every metric name that exists in the database."""
    rows = _fetch_all("SELECT name FROM metrics ORDER BY name ASC;")
    return [r[0] for r in rows]


def lookup_metric_id(metric_name: str) -> int:
    """Return the internal numeric ID for a given metric name.

    Many other tools accept *metric_id* instead of the human-readable name so
    that an agent has to translate between the two.  The indirection is meant
    to create an additional reasoning hop.
    """
    metric_id, = _fetch_one("SELECT metric_id FROM metrics WHERE name=?;", (metric_name,))
    return metric_id


def get_metric_value_by_id(year: int, metric_id: int) -> Tuple[float, str]:
    """Fetch the recorded value *and* its unit name for a metric in a year.

    Example:
        >>> mid = lookup_metric_id("investment_advisory_revenue")
        >>> val, unit = get_metric_value_by_id(2008, mid)
        # val -> 1.76 , unit -> "billion"
    """
    year_id = _get_year_id(year)
    query = """
        SELECT mf.value, u.unit_name
          FROM metric_facts AS mf
          JOIN units        AS u  USING(unit_id)
         WHERE mf.metric_id=? AND mf.year_id=?;
    """
    value, unit_name = _fetch_one(query, (metric_id, year_id))
    return float(value), unit_name


def get_delta_between_years(metric_id: int, from_year: int, to_year: int) -> Tuple[float, str]:
    """Return the absolute delta (to_year − from_year) for *metric_id*.

    A negative answer means the metric decreased in *to_year* relative to
    *from_year*.  Both the numeric value and its unit name are returned.
    """
    from_id = _get_year_id(from_year)
    to_id   = _get_year_id(to_year)
    query = """
        SELECT delta_value, u.unit_name
          FROM metric_deltas AS md
          JOIN units         AS u  USING(unit_id)
         WHERE md.metric_id=? AND md.from_year_id=? AND md.to_year_id=?;
    """
    value, unit = _fetch_one(query, (metric_id, from_id, to_id))
    return float(value), unit


def get_unit_conversion_factor_to_million(unit_name: str) -> Optional[float]:
    """Return the multiplier that converts the given unit *to millions of USD*.

    For example, 'billion' → 1000.0 .  If the unit does not represent a dollar
    amount (e.g. '%'), the function returns None.
    """
    row = _fetch_one("SELECT to_million_mult FROM units WHERE unit_name=?;", (unit_name,))
    return row[0]  # may be None


def convert_value(value: float, from_unit: str, to_unit: str) -> float:
    """Generic unit converter between 'million' and 'billion'.

    The conversion path always routes through the *millions* unit to minimise
    edge cases.
    """
    if from_unit == to_unit:
        return value

    # Two-step via millions: from_unit → million → to_unit
    mult_from = get_unit_conversion_factor_to_million(from_unit)
    mult_to   = get_unit_conversion_factor_to_million(to_unit)

    if mult_from is None or mult_to is None:
        raise ValueError(f"Cannot convert between non-monetary units ({from_unit} → {to_unit}).")

    value_in_mn = value * mult_from         # now in millions
    target_val  = value_in_mn / mult_to     # scale to requested unit
    return target_val

# ---------------------------------------------------------------------------
# A COUPLE OF RED-HERRING / DISTRACTION TOOLS -------------------------------
# ---------------------------------------------------------------------------

def get_random_fact_about_operating_expenses(year: int) -> str:
    """Return a textual blurb about operating expenses for the given year.

    This tool is *irrelevant* to the target question but may distract a naive
    agent that grabs the first seemingly useful function.
    """
    try:
        mid = lookup_metric_id("operating_expenses")
        val, unit = get_metric_value_by_id(year, mid)
        return f"Operating expenses were {val} {unit} in {year}."
    except Exception:
        return f"No operating-expense data available for {year}."