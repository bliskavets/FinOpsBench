import argparse
import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

"""
Agent: Celanese-Debt-Average
===========================
This script is the interface between the evaluation harness and either
1) a real LLM (via the `smolagents` package) or
2) a deterministic local fallback implementation.

It MUST accept the following CLI arguments (all required by the harness):
    --system_prompt_file   path to the plain-text system prompt
    --output               file where the final answer (string) is written
    --output_verbose       JSON file with the agent's reasoning / trace
    --model_name           HF / OpenAI chat-model id (passed to smolagents)
    --api_key              API key for the LLM provider (may be empty)
    --api_base             optional custom base URL for the LLM provider

The agent relies on the *augmented* synthetic database and on the public
helper functions defined in `tools_augmented.py`.
"""

###############################################################################
# 0️⃣  Make sure the augmented SQLite database exists                         #
###############################################################################

DB_PATH = "synthetic_finance.db"

def _db_contains_celanese(conn: sqlite3.Connection) -> bool:
    """Return True iff the *companies* table already contains Celanese."""
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT 1 FROM companies WHERE company_name = 'Celanese Corporation' LIMIT 1;"
        )
        return cur.fetchone() is not None
    except sqlite3.OperationalError:
        # Database exists but schema is missing ⇒ treat as not populated.
        return False

def _ensure_database_ready() -> None:
    """Create/populate the augmented DB if it is missing or empty."""
    needs_generation = not os.path.exists(DB_PATH)
    if not needs_generation:
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        needs_generation = not _db_contains_celanese(conn)
        conn.close()

    if needs_generation:
        # Generate the database on-the-fly.
        import synthetic_db_generator_augmented as _gen  # pylint: disable=import-error

        _gen.main()  # writes to the default DB_PATH

_ensure_database_ready()

###############################################################################
# 1️⃣  Import public tool layer (safe now that DB exists)                    #
###############################################################################

from tools_augmented import (  # noqa: E402 – import after DB prep
    list_company_names,
    list_statement_dates,
    get_latest_statement_date,
    get_schedule_id,
    get_maturity_amount,
    list_maturities_for_range,
    compute_average,
)

PUBLIC_TOOLS = [
    list_company_names,
    list_statement_dates,
    get_latest_statement_date,
    get_schedule_id,
    get_maturity_amount,
    list_maturities_for_range,
    compute_average,
]

###############################################################################
# 2️⃣  Try to wire-up smolagents                                             #
###############################################################################

try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError:  # smolagents not available in the environment
    ToolCallingAgent = None  # type: ignore
    _tool = None  # type: ignore


def _wrap_tool(fn):
    """Apply @tool decorator when smolagents is available."""
    return _tool(fn) if _tool is not None else fn

TOOLS_FOR_AGENT = [_wrap_tool(t) for t in PUBLIC_TOOLS]

###############################################################################
# 3️⃣  Deterministic offline solver (no LLM required)                        #
###############################################################################

def _solve_offline() -> str:
    """Compute the required average using the helper tools (no LLM)."""
    company = "Celanese Corporation"
    start_year, end_year = 2006, 2010

    # Plan:
    #   1. Get the latest statement date for the company.
    #   2. Obtain the schedule_id for that date.
    #   3. Pull all maturities between 2006-2010.
    #   4. Compute and format the arithmetic average.
    latest_date = get_latest_statement_date(company)
    schedule_id = get_schedule_id(company, latest_date)
    year_amount_pairs: List[tuple[int, int]] = list_maturities_for_range(
        schedule_id, start_year, end_year
    )
    amounts = [amt for _yr, amt in year_amount_pairs]
    avg = compute_average(amounts)
    return f"{avg:.1f}" if avg % 1 else str(int(avg))

###############################################################################
# 4️⃣  CLI entry-point                                                       #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="QA agent – Celanese debt schedule")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide execution mode -------------------------------------------------
    use_llm = ToolCallingAgent is not None and args.api_key not in (None, "")

    if use_llm:
        # ---------------- ONLINE (LLM) ------------------------------------
        model = OpenAIModel(
            model_id=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
        agent = ToolCallingAgent(
            tools=TOOLS_FOR_AGENT,
            model=model,
            max_steps=12,
            verbosity_level=0,
            return_full_result=True,
        )
        run_result = agent.run(system_prompt)
        answer = str(run_result.output).strip()
        verbose_payload: Dict[str, Any] = {
            "mode": "online-llm",
            "messages": [m.__dict__ for m in run_result.messages],  # type: ignore[attr-defined]
            "output": answer,
        }
    else:
        # ---------------- OFFLINE fallback --------------------------------
        answer = _solve_offline()
        verbose_payload = {
            "mode": "offline-direct",
            "steps": [
                "get_latest_statement_date",
                "get_schedule_id",
                "list_maturities_for_range 2006-2010",
                "compute_average",
            ],
            "output": answer,
            "prompt_excerpt": system_prompt[:200],
        }

    # Persist results -------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))

    # Echo answer to stdout (useful for humans)
    print(answer)


if __name__ == "__main__":
    main()