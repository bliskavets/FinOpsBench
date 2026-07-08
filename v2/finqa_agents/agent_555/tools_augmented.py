"""tools_augmented.py – richer toolset wired to the *augmented* synthetic_finance.db
==========================================================================
Each public function in this module is a tool an agent can invoke through
smol-agents' ToolCalling interface.  All tools hide the raw SQL layer and
expose concise semantic capabilities instead.

Design goals
------------
1. Two-level reasoning: the percentage attached to a *business metric* is **not**
   stored outright; rather, it is the SUM of several component rows.  An agent
   therefore needs at least two hops per metric:
      a. obtain the component values (level-1 tools)
      b. aggregate them (level-2 tool) to recover the percentage
2. Distractors: extra metrics & helper tools that do not help answer the task
   but look plausible.
3. Safety checks: clear exceptions when a metric/name is unknown so that agents
   can handle errors explicitly.
"""
from __future__ import annotations

import sqlite3
from typing import List, Dict

_DB_PATH = "synthetic_finance.db"  # Path written by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _connect():
    return sqlite3.connect(_DB_PATH)


def _fetch_component_values(metric_name: str) -> List[int]:
    """Return all integer *value_int* entries for **metric_name**.
    Raises KeyError if the metric does not exist or has no components.
    """
    conn = _connect()
    cur = conn.cursor()

    cur.execute("SELECT id FROM metrics WHERE name = ?", (metric_name,))
    row = cur.fetchone()
    if row is None:
        conn.close()
        raise KeyError(f"Metric '{metric_name}' not present in the database.")

    metric_id = row[0]
    cur.execute(
        "SELECT value_int FROM metric_components WHERE metric_id = ? ORDER BY id", (metric_id,)
    )
    values = [int(r[0]) for r in cur.fetchall()]
    conn.close()

    if not values:
        raise KeyError(f"Metric '{metric_name}' has no component rows.")
    return values


# ---------------------------------------------------------------------------
# Public tool definitions
# ---------------------------------------------------------------------------

# 1) **Exploration helpers** --------------------------------------------------

def list_all_metric_names() -> List[str]:
    """Return a list of *all* business metric names present in the DB.
    Useful for exploration – not strictly required for the target question.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def pick_random_metric() -> str:
    """Return a random metric name.  Purely a distractor utility."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY RANDOM() LIMIT 1")
    row = cur.fetchone()
    conn.close()
    return row[0]

# 2) **Level-1: component retrievers** ---------------------------------------

def get_unit_shipments_change_components() -> List[int]:
    """Return component values that constitute the *unit_shipments_change* metric."""
    return _fetch_component_values("unit_shipments_change")


def get_home_business_sales_change_components() -> List[int]:
    """Return component values that constitute the *home_business_sales_change* metric."""
    return _fetch_component_values("home_business_sales_change")


def get_worldwide_handset_market_change_components() -> List[int]:
    """Return component values for *worldwide_handset_market_change*."""
    return _fetch_component_values("worldwide_handset_market_change")


def get_segment_market_share_components() -> List[int]:
    """Return component values for *segment_market_share*."""
    return _fetch_component_values("segment_market_share")

# Distractor component fetchers ------------------------------------------------

def get_asp_decrease_components() -> List[int]:
    """Return component values for the Average Selling Price decrease metric (irrelevant)."""
    return _fetch_component_values("asp_decrease")

# 3) **Level-2: numeric aggregators** ----------------------------------------

def aggregate_components(values: List[int]) -> int:
    """Return the SUM of integer *values*.
    Agents should call a *_components()* tool first, then feed its output here.
    """
    if not values:
        raise ValueError("aggregate_components() received an empty list.")
    if not all(isinstance(v, int) for v in values):
        raise TypeError("aggregate_components() expects a list of ints.")
    return sum(values)


def combine_percentages(partials: List[int]) -> int:
    """Sum already-computed metric percentages into a final consolidated figure.
    Essentially identical to *aggregate_components* but kept separate to hint a
    conceptual difference (intra-metric vs. inter-metric aggregation).
    """
    return aggregate_components(partials)

# Convenience – single-shot metric getter -------------------------------------

def get_metric_percentage(metric_name: str) -> int:
    """Return the *total* percentage for **metric_name** in one hop.
    This bypasses the multi-stage reasoning, hence it is documented as a
    convenience helper – an agent that finds it can compute an individual metric
    quickly but still needs to gather and sum four of them.
    """
    values = _fetch_component_values(metric_name)
    return aggregate_components(values)
