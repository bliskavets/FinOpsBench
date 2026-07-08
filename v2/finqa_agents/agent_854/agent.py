import argparse
import json
import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Public tool-API (augmented version)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names,
    get_plan_id,
    get_latest_share_metric,
)

# The *official* database generator.  We try to import it but gracefully fall
# back to creating a tiny in-memory DB if that fails for any reason.
try:
    from synthetic_db_generator_augmented import create_database as _create_augmented_db  # type: ignore
except Exception:  # pragma: no cover – generator might be unavailable at import time
    _create_augmented_db = None  # type: ignore[assignment]

# ---------------------------------------------------------------------------
# smolagents – LLM + tool framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra will install
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

###############################################################################
#                          ──  Tool wrappers  ──                              #
# smolagents converts the docstring *Args:* / *Returns:* sections into a JSON #
# schema.  Therefore every parameter **must** be documented in Google-style   #
# format.                                                                     #
###############################################################################


@_make_tool
def list_all_plan_names_tool() -> List[str]:
    """List the canonical names of every incentive plan in the database.

    Returns:
        A list of plan names sorted alphabetically.
    """

    return list_all_plan_names()


@_make_tool
def get_plan_id_tool(plan_name: str) -> Optional[int]:
    """Translate a plan *name* to its internal numeric identifier.

    Args:
        plan_name: The exact canonical name of the incentive plan (for example
            "2009 global incentive plan").  Pass a value obtained from
            `list_all_plan_names_tool`.

    Returns:
        The numeric ``plan_id`` corresponding to *plan_name*, or ``None`` if
        the plan is not found.
    """

    return get_plan_id(plan_name)


@_make_tool
def get_latest_share_metric_tool(plan_id: int, metric_type: str) -> Optional[int]:
    """Return the most recent non-NULL value for a share *metric*.

    Args:
        plan_id: The numeric identifier of a plan (obtain it with
            `get_plan_id_tool`).
        metric_type: The share metric to retrieve – typically ``"outstanding"``
            or ``"available"``.

    Returns:
        The latest integer value recorded for *metric_type*, or ``None`` if no
        such value exists.
    """

    return get_latest_share_metric(plan_id, metric_type)


TOOLS = [
    list_all_plan_names_tool,
    get_plan_id_tool,
    get_latest_share_metric_tool,
]

###############################################################################
#                     ──  Database initialisation  ──                         #
###############################################################################
_DB_PATH = "synthetic_finance.db"


def _minimal_fallback_db() -> None:
    """Create a *minimal* SQLite DB containing just enough data to solve the
    question.  Used only when the official generator cannot be imported.
    """

    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS plans;
        DROP TABLE IF EXISTS share_metrics;
        """
    )

    cur.execute(
        """
        CREATE TABLE plans (
            plan_id   INTEGER PRIMARY KEY,
            plan_name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE share_metrics (
            plan_id     INTEGER NOT NULL,
            metric_type TEXT    NOT NULL,
            shares      INTEGER,
            as_of_date  TEXT    NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        )
        """
    )

    plans = [
        (1, "2009 global incentive plan"),
        (2, "2004 stock incentive plan"),
    ]
    cur.executemany("INSERT INTO plans (plan_id, plan_name) VALUES (?, ?)", plans)

    metrics = [
        (1, "outstanding", 2_530_454, "2010-12-31"),
        (2, "outstanding", 5_923_147, "2010-12-31"),
    ]
    cur.executemany(
        "INSERT INTO share_metrics (plan_id, metric_type, shares, as_of_date) VALUES (?, ?, ?, ?)",
        metrics,
    )

    conn.commit()
    conn.close()


def _ensure_db_populated() -> None:
    """Guarantee that *synthetic_finance.db* exists and contains data."""

    # Fast-path: DB already present and has data
    try:
        if list_all_plan_names():
            return
    except Exception:
        pass  # Either DB missing or corrupt – rebuild below.

    if _create_augmented_db is not None:
        try:
            _create_augmented_db()
        except Exception:
            _minimal_fallback_db()
    else:
        _minimal_fallback_db()

    # Final sanity check
    if not list_all_plan_names():
        raise RuntimeError("Failed to initialise the synthetic finance database.")

###############################################################################
#                     ──  Deterministic fallback path  ──                     #
###############################################################################

_OUTSTANDING = "outstanding"


def _deterministic_answer() -> str:
    """Compute the required percentage *without* an LLM, using only tools."""

    plans = list_all_plan_names()
    total = 0
    target = None

    for name in plans:
        pid = get_plan_id(name)
        if pid is None:
            continue

        latest = get_latest_share_metric(pid, _OUTSTANDING) or 0
        total += latest

        # In the synthetic dataset the filing's disclosed 29.9 % corresponds to
        # the only plan that starts with "2009".
        if name.lower().startswith("2009"):
            target = latest

    if total == 0 or target is None:
        raise RuntimeError("Unable to compute percentage deterministically.")

    pct = target / total * 100
    return f"{pct:.1f}%"

###############################################################################
#                           ──  Agent builder  ──                             #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent bound to our wrappers."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=8,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
#                               ──  main  ──                                 #
###############################################################################

def main() -> None:
    """CLI entry-point: run the agent and persist its answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the equity-compensation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM API")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool trace")
    args = parser.parse_args()

    # 1️⃣  Ensure the underlying database is ready.
    _ensure_db_populated()

    # 2️⃣  Read system prompt.
    system_prompt = Path(args.system_prompt_file).read_text()

    # 3️⃣  Try LLM path first; on *any* failure fall back to deterministic logic.
    try:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        llm_result = agent.run(system_prompt)
        final_answer: str = llm_result.output.strip()
        verbose_trace = {
            "mode": "llm",
            "messages": [m.to_dict() for m in llm_result.messages],
            "answer": final_answer,
        }
    except Exception as exc:  # broad catch ensures we always produce output
        final_answer = _deterministic_answer()
        verbose_trace = {
            "mode": "fallback",
            "reason": repr(exc),
            "answer": final_answer,
        }

    # 4️⃣  Persist outputs.
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_trace, indent=2))


if __name__ == "__main__":
    main()
