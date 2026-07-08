import argparse
import json
import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite database exists and has the expected schema
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance_augmented.db"

try:
    from synthetic_db_generator_augmented import create_schema, populate_data
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "synthetic_db_generator_augmented.py must be present in the working "
        "directory so the agent can build the database."
    ) from exc


def _ensure_augmented_db() -> None:
    """Create (or refresh) the augmented finance database.

    The helper calls *create_schema* (which drops any legacy tables that might
    conflict) and then *populate_data* so that every tool can safely query the
    DB.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


_ensure_augmented_db()

# ---------------------------------------------------------------------------
# smolagents imports – required for tool wrapping and agent orchestration
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in the evaluation "
        "environment (pip install smolagents)."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_alias_to_official,
    list_all_series,
    get_annual_return_for_official,
    calculate_difference_between_official,
    get_monthly_return_for_official,  # noise / distraction
)

# ---------------------------------------------------------------------------
# Wrap every domain function with @tool so that the LLM can invoke it.
# Each docstring MUST contain an "Args:" section naming every parameter so
# that smolagents can build a JSON schema without errors.
# ---------------------------------------------------------------------------


@_make_tool
def resolve_alias_to_official_tool(alias_name: str) -> str:  # noqa: D401
    """Resolve an alias to its canonical series name.

    Args:
        alias_name: Any case-insensitive alias, e.g. ``"apple inc ."`` or
            ``"aapl"``.

    Returns:
        The official series name stored in the database (e.g. ``"Apple Inc."``).
    """
    return resolve_alias_to_official(alias_name)


@_make_tool
def list_all_series_tool() -> List[str]:  # noqa: D401
    """List every official series name present in the database.

    Args:
        None

    Returns:
        A list of canonical series names sorted alphabetically.
    """
    return list_all_series()


@_make_tool
def get_annual_return_for_official_tool(official_name: str, year: int) -> float:  # noqa: D401
    """Retrieve a yearly cumulative total shareholder return figure.

    Args:
        official_name: The canonical series name as returned by
            ``resolve_alias_to_official_tool``.
        year: The fiscal year of interest (e.g. ``2014``).

    Returns:
        The cumulative TSR value indexed to $100 in 2013.
    """
    return get_annual_return_for_official(official_name, year)


@_make_tool
def calculate_difference_between_official_tool(
    first_official_name: str, second_official_name: str, year: int
) -> float:  # noqa: D401
    """Calculate the performance gap between two series for a given year.

    Args:
        first_official_name: Canonical name of the *first* series (minuend).
        second_official_name: Canonical name of the *second* series (subtrahend).
        year: Fiscal year to compare (e.g. ``2014``).

    Returns:
        ``first – second`` cumulative TSR difference.  A positive number means
        the first series out-performed the second.
    """
    return calculate_difference_between_official(first_official_name, second_official_name, year)


@_make_tool
def get_monthly_return_for_official_tool(official_name: str, year: int, month: int) -> float:  # noqa: D401
    """Retrieve a *monthly* TSR figure.  Mostly a distraction tool.

    Args:
        official_name: Canonical series name.
        year: Fiscal year (e.g. ``2015``).
        month: Calendar month (``1`` = January … ``12`` = December).

    Returns:
        Cumulative TSR value at the end of the specified month.
    """
    return get_monthly_return_for_official(official_name, year, month)


# ---------------------------------------------------------------------------
# Helper that bundles the tools and the LLM into a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Chat-model identifier understood by *smolagents* (defaults
            to an OpenAI model).
        api_key: Optional API key for the model provider.
        api_base: Optional non-default API base URL.

    Returns:
        A ready-to-use ``ToolCallingAgent`` wired to our finance tools.
    """
    tools = [
        resolve_alias_to_official_tool,
        list_all_series_tool,
        get_annual_return_for_official_tool,
        calculate_difference_between_official_tool,
        get_monthly_return_for_official_tool,  # intentional noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(tools=tools, model=model, max_steps=10, return_full_result=True)


# ---------------------------------------------------------------------------
# CLI entry-point – what the evaluation harness will invoke.
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the Apple vs. S&P IT index QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the selected model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="File where the agent's reasoning / tool-call trace will be stored (JSON)",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": run_result.output,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
