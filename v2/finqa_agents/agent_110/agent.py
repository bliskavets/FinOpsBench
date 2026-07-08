import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# smolagents imports ---------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool implementations (live in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    get_consolidated_entity_ids,
    get_entity_id_by_name,
    get_year_end_unrecognized_tax_balance,
    calculate_difference,
    get_segment_financials,
    get_fx_rate,
)

# ---------------------------------------------------------------------------
# Wrapper functions exposed to the LLM (all MUST have return-type annotations)
# ---------------------------------------------------------------------------

@make_tool
def list_all_entities_tool() -> List[str]:
    """Return the names of all legal entities present in the database.

    Returns:
        List[str]: Alphabetically sorted list of entity names.
    """
    return list_all_entities()


@make_tool
def get_consolidated_entity_ids_tool() -> List[int]:
    """Return the internal *entity_id* values representing consolidated results.

    Returns:
        List[int]: One or more IDs whose financials are consolidated.
    """
    return get_consolidated_entity_ids()


@make_tool
def get_entity_id_by_name_tool(name: str) -> int:
    """Translate a human-readable entity *name* into its internal **entity_id**.

    Args:
        name (str): Exact entity name, e.g. "AES Consolidated".
    Returns:
        int: Corresponding entity_id.
    """
    return get_entity_id_by_name(name)


@make_tool
def get_year_end_unrecognized_tax_balance_tool(entity_id: int, year: int) -> int:
    """Fetch the year-end balance of unrecognized tax benefits.

    Args:
        entity_id (int): Internal identifier of the entity.
        year (int): Fiscal year (e.g. 2016).
    Returns:
        int: Balance in millions of USD at 31-Dec of the given year.
    """
    return get_year_end_unrecognized_tax_balance(entity_id, year)


@make_tool
def calculate_difference_tool(later_balance: int, earlier_balance: int) -> int:
    """Return *later_balance − earlier_balance*.

    Args:
        later_balance (int): Balance for the more recent year.
        earlier_balance (int): Balance for the prior year.
    Returns:
        int: Net change in millions.
    """
    return calculate_difference(later_balance, earlier_balance)


# ------------------------- Distractor / noise tools -------------------------
@make_tool
def get_segment_financials_tool(segment_name: str) -> Tuple[int, int]:
    """Return revenue and operating income for a business segment. (Distractor)

    Args:
        segment_name (str): Segment label, e.g. "Utilities".
    Returns:
        Tuple[int, int]: (revenue_million, operating_income_million).
    """
    return get_segment_financials(segment_name)


@make_tool
def get_fx_rate_tool(currency: str, year: int = 2016) -> float:
    """Return FX rate currency→USD for *year*. (Distractor)

    Args:
        currency (str): ISO currency code (e.g. "EUR").
        year (int, optional): Year, default 2016.
    Returns:
        float: FX rate.
    """
    return get_fx_rate(currency, year)


# ---------------------------------------------------------------------------
# Agent factory --------------------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents ToolCallingAgent wired to our wrappers."""

    tools = [
        list_all_entities_tool,
        get_consolidated_entity_ids_tool,
        get_entity_id_by_name_tool,
        get_year_end_unrecognized_tax_balance_tool,
        calculate_difference_tool,
        # distractors
        get_segment_financials_tool,
        get_fx_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=2,
    )


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-enabled financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Create agent & run
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"output": final_answer, "messages": agent_result.messages}, default=str, indent=2)
    )


if __name__ == "__main__":
    main()
