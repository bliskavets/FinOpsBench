import argparse
import json
import sqlite3
from pathlib import Path
from typing import List, Dict, Optional, Any

# ---------------------------------------------------------------------------
# 3rd-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – expected in eval container
    raise ImportError(
        "The 'smolagents' package is required to run this agent. Install it with\n        `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Project-specific helpers coming from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_instruments_by_interest_type,
    get_instrument_ids_linked_to_proceeds,
    get_proceeds_amount,
    calculate_percentage,
    list_random_instruments,
    list_available_proceeds_categories,
    DB_PATH,  # path to the SQLite DB created earlier
)

###############################################################################
# JSON-schema-friendly **wrapper** tools
###############################################################################


@_tool
def list_instruments_by_interest_type_tool(interest_type: str) -> List[Dict[str, Any]]:
    """Return every debt instrument whose *interest_type* matches the string.

    Args:
        interest_type: The interest type to filter by (e.g., "floating" or "fixed").

    Returns:
        A list of instrument dicts containing id, description, maturity_year and amount_millions.
    """
    return list_instruments_by_interest_type(interest_type)


# ---------------------------------------------------------------------------
# Work with **IDs** so that the JSON schema is simple (array[int])
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to run a SELECT against the finance DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


@_tool
def filter_instrument_ids_by_year_tool(instrument_ids: List[int], years: List[int]) -> List[int]:
    """Filter *instrument_ids* keeping only those whose maturity year is in *years*.

    Args:
        instrument_ids: List of instrument primary-key IDs to inspect.
        years: Target maturity years to keep (e.g., [2015, 2016]).

    Returns:
        A sub-list of *instrument_ids* whose associated maturity_year is contained in *years*.
    """
    if not instrument_ids:
        return []
    placeholders = ",".join(["?"] * len(instrument_ids))
    qry = f"SELECT id, maturity_year FROM debt_instruments WHERE id IN ({placeholders})"
    rows = _fetch_all(qry, tuple(instrument_ids))
    years_set = set(years)
    return [row[0] for row in rows if row[1] in years_set]


@_tool
def sum_instrument_amounts_by_ids_tool(instrument_ids: List[int]) -> float:
    """Sum the *amount_millions* for the supplied instrument IDs.

    Args:
        instrument_ids: List of debt_instruments.id values.

    Returns:
        Total amount (float, in millions of USD). Returns 0.0 if *instrument_ids* is empty.
    """
    if not instrument_ids:
        return 0.0
    placeholders = ",".join(["?"] * len(instrument_ids))
    qry = f"SELECT SUM(amount_millions) FROM debt_instruments WHERE id IN ({placeholders})"
    rows = _fetch_all(qry, tuple(instrument_ids))
    return float(rows[0][0] or 0.0)


@_tool
def get_proceeds_amount_tool(category: str) -> float:
    """Return the amount_millions stored for a proceeds *category*.

    Args:
        category: Name of the proceeds category (e.g., "net proceeds"). Case-insensitive.

    Returns:
        The amount in millions of USD associated with the given proceeds category.
    """
    return get_proceeds_amount(category)


@_tool
def get_instrument_ids_linked_to_proceeds_tool(category: str) -> List[int]:
    """Return IDs of instruments that contribute to the named proceeds *category*.

    Args:
        category: Proceeds bucket to explore (e.g., "net proceeds").

    Returns:
        List of instrument IDs linked to the specified proceeds category.
    """
    return get_instrument_ids_linked_to_proceeds(category)


@_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Compute (part / whole × 100) and return the value as a percentage string.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        precision: Number of decimal places to round to (default is 2).

    Returns:
        Percentage string such as "37.81%".
    """
    return calculate_percentage(part, whole, precision)

###############################################################################
#  Distractor / exploration tools – keep their simple signatures
###############################################################################


@_tool
def list_random_instruments_tool(limit: int = 5) -> List[Dict[str, Any]]:
    """Return *limit* random debt instruments (purely for exploration).

    Args:
        limit: Maximum number of random instruments to return.

    Returns:
        A list of randomly-selected instrument dictionaries.
    """
    return list_random_instruments(limit)


@_tool
def list_available_proceeds_categories_tool() -> List[str]:
    """Return every proceeds category present in the database.

    Returns:
        A list of proceeds category names.
    """
    return list_available_proceeds_categories()

###############################################################################
# Build the ToolCallingAgent wired up with the above tools
###############################################################################


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a smolagents ToolCallingAgent with our wrappers."""

    tool_registry = [
        # Core tools for the optimal reasoning path
        list_instruments_by_interest_type_tool,
        filter_instrument_ids_by_year_tool,
        sum_instrument_amounts_by_ids_tool,
        get_instrument_ids_linked_to_proceeds_tool,
        get_proceeds_amount_tool,
        calculate_percentage_tool,
        # Optional / distractor tools
        list_random_instruments_tool,
        list_available_proceeds_categories_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################


def main() -> None:
    """Run the LLM-powered agent and persist both terse & verbose outputs."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer = run_result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": run_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()