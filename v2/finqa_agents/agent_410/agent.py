import argparse
import json
import os
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite database exists before the tools are invoked.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database, DEFAULT_DB_PATH

if not os.path.exists(DEFAULT_DB_PATH):
    # Create the DB file the first time the agent is run. The generator is
    # idempotent and will (re)create all objects as needed.
    create_database(DEFAULT_DB_PATH)

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as smol_tool
except ImportError as exc:  # pragma: no cover – expected in the eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic utilities (real implementation lives in
# tools_augmented.py).  We import them and expose each one as a smolagents
# tool so that the LLM may call them during the conversation.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    search_categories,
    get_category_id,
    list_reporting_periods,
    get_amount_due,
    get_total_obligations,
    format_percentage,
    list_categories_by_sector,
    get_random_noise_obligation,
)

###############################################################################
# Tool wrappers – every function is decorated so that the agent can discover  #
# and invoke it.  Docstrings follow the Google-style "Args:" section so that  #
# smolagents can auto-derive JSON schemas without errors.                     #
###############################################################################

@smol_tool
def list_all_categories_tool() -> List[str]:
    """Return the names of every obligation category stored in the database."""
    return list_all_categories()


@smol_tool
def search_categories_tool(keyword: str) -> List[str]:
    """Perform a case-insensitive substring search on obligation-category names.

    Args:
        keyword: A fragment of the category name to look for (e.g. "property").

    Returns:
        A list with all matching category names ordered alphabetically.
    """
    return search_categories(keyword)


@smol_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a human-readable category name into its numeric identifier.

    Args:
        category_name: The exact category label as returned by other tools.

    Returns:
        The primary-key integer id for that category.
    """
    return get_category_id(category_name)


@smol_tool
def list_reporting_periods_tool() -> List[str]:
    """List the canonical time-bucket labels defined in the database."""
    return list_reporting_periods()


@smol_tool
def get_amount_due_tool(category_id: int, period_label: str) -> float:
    """Fetch the monetary amount scheduled for a particular obligation slice.

    Args:
        category_id: Numeric id of the obligation category.
        period_label: Time bucket label (e.g. "Less than 1 year").

    Returns:
        The amount due (float, same units as stored in the DB – millions).
    """
    return get_amount_due(category_id, period_label)


@smol_tool
def get_total_obligations_tool(category_id: int) -> float:
    """Return the aggregate contractual-obligation amount for a category.

    Args:
        category_id: Numeric id of the obligation category.

    Returns:
        The total amount across all periods (float).
    """
    return get_total_obligations(category_id)


@smol_tool
def format_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Format part/whole as a percentage string.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        decimals: Number of decimal places to retain (default 1).

    Returns:
        Percentage formatted as a string with a trailing "%" sign.
    """
    return format_percentage(part, whole, decimals)


@smol_tool
def list_categories_by_sector_tool(sector_name: str) -> List[str]:
    """Return all obligation categories that belong to a given business sector.

    Args:
        sector_name: The sector label to filter on (e.g. "Insurance").

    Returns:
        Alphabetically-sorted list of category names for that sector.
    """
    return list_categories_by_sector(sector_name)


@smol_tool
def get_random_noise_obligation_tool() -> tuple[str, str, float]:
    """Fetch a random (category_name, period_label, amount) triple from noise rows."""
    return get_random_noise_obligation()


###############################################################################
# Helper – construct the ToolCallingAgent wired up with every exposed tool    #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a smolagents ToolCallingAgent instance with all wrapped tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_all_categories_tool,
        search_categories_tool,
        get_category_id_tool,
        list_reporting_periods_tool,
        get_amount_due_tool,
        get_total_obligations_tool,
        format_percentage_tool,
        list_categories_by_sector_tool,
        get_random_noise_obligation_tool,
    ]

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,        # ample for such a small reasoning task
        verbosity_level=20,  # capture intermediate messages for debugging
        return_full_result=True,
    )


###############################################################################
# Main CLI entry-point                                                        #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Text file containing the system prompt")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI-compatible API key")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for OpenAI-compatible endpoint")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file that will store the full reasoning trace")
    args = parser.parse_args()

    # -----------------------------------------------------------
    # 1) Read the system prompt from disk
    # -----------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # -----------------------------------------------------------
    # 2) Build and execute the agent
    # -----------------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # -----------------------------------------------------------
    # 3) Persist outputs for downstream grading / debugging
    # -----------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
