import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents                                                                       
# ---------------------------------------------------------------------------
from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific raw functions (augmented tool layer)                         
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id,
    list_eps_types,
    get_eps_type_id,
    fetch_eps_value,
    calculate_percentage_change,
    get_company_revenue,  # distractor
    DB_PATH,
)

# Ensure the SQLite DB exists so that tool functions will work no matter the
# evaluation order.
from synthetic_db_generator_augmented import build_augmented_db


# ---------------------------------------------------------------------------
# 🛠️  TOOL WRAPPERS (each needs explicit type hints for smolagents)           
# ---------------------------------------------------------------------------

@make_tool
def list_all_companies_tool() -> List[Dict[str, Any]]:
    """Return a catalogue of every company in the database.

    Returns:
        List[Dict[str, Any]]: A list where each element has keys ``id``,
        ``ticker`` and ``name``.
    """
    return list_all_companies()


@make_tool
def get_company_id_tool(identifier: str) -> int:
    """Convert a company *identifier* (ticker or name) to its internal id.

    Args:
        identifier (str): Company ticker (e.g. ``"BLL"``) or full name
            (e.g. ``"Ball Corporation"``); case-insensitive.

    Returns:
        int: Surrogate ``company_id``.
    """
    return get_company_id(identifier)


@make_tool
def list_eps_types_tool() -> List[str]:
    """List all EPS type labels stored in the system.

    Returns:
        List[str]: EPS labels such as ``"adjusted"`` or ``"as_reported"``.
    """
    return list_eps_types()


@make_tool
def get_eps_type_id_tool(label: str) -> int:
    """Translate an EPS label to its internal id.

    Args:
        label (str): EPS label (case-insensitive).

    Returns:
        int: ``eps_type_id`` corresponding to the label.
    """
    return get_eps_type_id(label)


@make_tool
def fetch_eps_value_tool(company_id: int, year: int, eps_type_id: int) -> float:
    """Retrieve the EPS value for a company / year / EPS type.

    Args:
        company_id (int): Internal company id.
        year (int): Fiscal year.
        eps_type_id (int): Internal EPS type id.

    Returns:
        float: EPS value (USD per diluted share).
    """
    return fetch_eps_value(company_id, year, eps_type_id)


@make_tool
def calculate_percentage_change_tool(previous: float, current: float) -> float:
    """Compute percentage change using ``((current - previous)/previous)*100``.

    Args:
        previous (float): Earlier value.
        current (float): Later value.

    Returns:
        float: Percentage change.
    """
    return calculate_percentage_change(previous, current)


# ───────────────────────────────── Distractor ───────────────────────────────
@make_tool
def get_company_revenue_tool(identifier: str, year: int) -> float:
    """Return company revenue for the given year (distractor).

    Args:
        identifier (str): Company name or ticker.
        year (int): Fiscal year.

    Returns:
        float: Revenue in millions of USD.
    """
    return get_company_revenue(identifier, year)


# ---------------------------------------------------------------------------
# Agent construction                                                          
# ---------------------------------------------------------------------------

def ensure_database_exists() -> None:
    """Create the augmented DB on-the-fly if it is missing."""
    if not os.path.exists(DB_PATH):
        build_augmented_db(DB_PATH)


def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the financial toolkit."""

    tool_objects = [
        list_all_companies_tool,
        get_company_id_tool,
        list_eps_types_tool,
        get_eps_type_id_tool,
        fetch_eps_value_tool,
        calculate_percentage_change_tool,
        get_company_revenue_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI                                                                        
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Ball-Corp EPS Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="System-prompt txt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name")
    parser.add_argument("--api_key", default=None, help="API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL")
    args = parser.parse_args()

    # Ensure DB present
    ensure_database_exists()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Save outputs
    Path(args.output).write_text(result.output.strip())

    serialisable_msgs = [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages]
    verbose_payload = {
        "answer": result.output,
        "messages": serialisable_msgs,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()