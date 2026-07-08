import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports – available in the evaluation runtime
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – clearer message if missing
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers from our augmented abstraction layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_plan_type_id as _find_plan_type_id,
    find_category_id as _find_category_id,
    get_amount_by_ids as _get_amount_by_ids,
    list_all_countries as _list_all_countries,
    list_years_for_plan as _list_years_for_plan,
)

###############################################################################
# 1.  Wrap raw functions as *smolagents* Tools                               #
###############################################################################


@_make_tool
def find_plan_type_id_tool(plan_name: str) -> int:
    """Return the internal identifier for the supplied plan name.

    Args:
        plan_name: The exact textual label of the plan (e.g., "Savings Plan").
    Returns:
        The integer ID that uniquely identifies the plan inside the database.
    """
    return _find_plan_type_id(plan_name)


@_make_tool
def find_category_id_tool(category_name: str) -> int:
    """Return the internal identifier for the supplied contribution category.

    Args:
        category_name: The textual label of the category (e.g.,
            "Participant Forfeitures" or "Discretionary Company Contribution").
    Returns:
        The integer ID for the category in the database.
    """
    return _find_category_id(category_name)


@_make_tool
def get_amount_by_ids_tool(
    year: int,
    plan_type_id: int,
    category_id: int,
    country: str = "domestic",
) -> float:
    """Return the monetary amount (in millions) for the composite key.

    Args:
        year: Fiscal year (e.g., 2018).
        plan_type_id: Numeric ID obtained via ``find_plan_type_id_tool``.
        category_id: Numeric ID obtained via ``find_category_id_tool``.
        country: Country label as stored in the DB (default ``"domestic"``).
    Returns:
        The amount in millions of USD that matches the parameters.
    """
    return _get_amount_by_ids(year, plan_type_id, category_id, country)


###############################################################################
# 2.  Supplementary / distraction tools                                      #
###############################################################################


@_make_tool
def list_all_countries_tool() -> List[str]:
    """Return every country label present in the database.

    This helper is **not** required for the optimal solution path but may aid
    exploratory reasoning.

    Returns:
        A list of distinct country strings sorted alphabetically.
    """
    return _list_all_countries()


@_make_tool
def list_years_for_plan_tool(plan_name: str) -> List[int]:
    """List the fiscal years for which any data exists for the given plan.

    Args:
        plan_name: The textual label of the plan whose years you want to list.
    Returns:
        A sorted list of integer years that contain data for the plan.
    """
    return _list_years_for_plan(plan_name)


###############################################################################
# 3.  Factory that builds the ToolCallingAgent                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` wired up with our tools."""

    tools = [
        find_plan_type_id_tool,
        find_category_id_tool,
        get_amount_by_ids_tool,
        list_all_countries_tool,   # distraction
        list_years_for_plan_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous reasoning budget
        verbosity_level=20,    # include intermediate messages in verbose log
        return_full_result=True,
    )


###############################################################################
# 4.  Command-line entry-point                                               #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent on a system prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's full reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the chosen LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the API endpoint")
    args = parser.parse_args()

    # 1️⃣  Read the task-specific system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist the terse answer and the verbose trace
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
