import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency – expected to be available in the evaluation runtime
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – environment will have it
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_categories,
    get_category_components,
    get_component_year_end_balance,
    get_total_balance_for_category,
    list_years_with_financial_data,
    get_marketing_reserve_balance,
    get_company_wide_liabilities,
)

###############################################################################
#                            TOOL WRAPPER FUNCTIONS                           #
###############################################################################
# All helpers are wrapped with the `@tool` decorator so that the LLM agent can #
# invoke them.  The docstrings follow *Google-style* formatting which the      #
# `smolagents` JSON-schema generator can reliably parse.                      #
###############################################################################


@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return the names of every balance category present in the database.

    Returns:
        List[str]: Alphabetically sorted category names.
    """

    return list_available_categories()


@_make_tool
def get_category_components_tool(category_name: str) -> List[str]:
    """Return all component names that belong to a category.

    Args:
        category_name (str): Name of the balance category whose components you
            want to list (e.g. "litigation_settlements").

    Returns:
        List[str]: Component names ordered by their internal identifier.
    """

    return get_category_components(category_name)


@_make_tool
def get_component_year_end_balance_tool(component_name: str, year: int) -> int:
    """Return the year-end balance for a single component.

    Args:
        component_name (str): Component whose balance is requested
            (e.g. "core_liability_balance").
        year (int): Calendar year for which the year-end figure is needed.

    Returns:
        int: Balance in *millions* of USD.
    """

    return get_component_year_end_balance(component_name, year)


@_make_tool
def get_total_balance_for_category_tool(category_name: str, year: int) -> int:
    """Return the aggregated year-end balance of an entire category.

    Args:
        category_name (str): Name of the balance category
            (e.g. "litigation_settlements").
        year (int): Calendar year of interest.

    Returns:
        int: Total balance for the category (millions of USD).
    """

    return get_total_balance_for_category(category_name, year)


@_make_tool
def list_years_with_financial_data_tool() -> List[int]:
    """Return the fiscal years for which any financial data exist.

    Returns:
        List[int]: Sorted list of calendar years present in the dataset.
    """

    return list_years_with_financial_data()


# ------------------------  Distractor / auxiliary tools  --------------------


@_make_tool
def get_marketing_reserve_balance_tool(year: int) -> int:
    """Return the *marketing_reserve* balance.  (Distractor.)

    Args:
        year (int): Calendar year whose marketing-reserve balance is requested.

    Returns:
        int: Balance in millions of USD.
    """

    return get_marketing_reserve_balance(year)


@_make_tool
def get_company_wide_liabilities_tool(year: int) -> int:
    """Return the grand total of all components across every category.

    Args:
        year (int): Calendar year for which to compute the grand total.

    Returns:
        int: Company-wide liabilities (millions of USD).
    """

    return get_company_wide_liabilities(year)


###############################################################################
#                               AGENT BUILDER                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools."""

    tools: List[Tool] = [
        list_available_categories_tool,
        get_category_components_tool,
        get_component_year_end_balance_tool,
        get_total_balance_for_category_tool,
        list_years_with_financial_data_tool,
        get_marketing_reserve_balance_tool,
        get_company_wide_liabilities_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # plenty for this task
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
#                               CLI INTERFACE                                 #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(
        description="Run the financial Q&A agent with tool-calling abilities."
    )
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File to which the agent's final answer is written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning chain & tool calls",
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (OpenAI-style)"
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument(
        "--api_base", default=None, help="Alternative OpenAI API base URL (optional)"
    )

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build and execute agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": getattr(agent_result, "messages", None),
        "tool_calls": getattr(agent_result, "tool_calls", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
