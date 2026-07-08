import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents 🧩
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – installed in the eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set) 💰
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_available_fiscal_years,
    list_cash_flow_classifications,
    list_categories_for_year,
    search_categories,
    get_cash_flow_amount,
    sum_cash_flows,
)

###############################################################################
# Wrap each helper with smolagents' @tool decorator so the LLM can invoke them
###############################################################################

@make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return the list of fiscal years for which any cash-flow data exists."""

    return list_available_fiscal_years()


@make_tool
def list_cash_flow_classifications_tool() -> List[str]:
    """Return the distinct *classifications* of cash-flow categories.

    Examples of classifications are ``operating``, ``investing``,
    ``financing`` and ``other``.
    """

    return list_cash_flow_classifications()


@make_tool
def list_categories_for_year_tool(fiscal_year: int, classification: Optional[str] = None) -> List[str]:
    """List cash-flow category names that have data for a given fiscal year.

    Args:
        fiscal_year: The fiscal year to query (e.g. ``2019``).
        classification: If provided, restrict the results to categories whose
            *classification* column matches this value (case-insensitive).
            Typical values are ``"operating"``, ``"investing"``,
            ``"financing"`` or ``"other"``.

    Returns:
        A list of category names that satisfy the requested criteria.
    """

    return list_categories_for_year(fiscal_year, classification=classification)


@make_tool
def search_categories_tool(keyword: str) -> List[str]:
    """Return category names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for inside the category names.

    Returns:
        A list of matching category names sorted alphabetically.
    """

    return search_categories(keyword)


@make_tool
def get_cash_flow_amount_tool(category_name: str, fiscal_year: int) -> float:
    """Return the signed cash-flow amount (in millions) for one category.

    Args:
        category_name: Exact cash-flow category name.
        fiscal_year: Fiscal year to query.

    Returns:
        The amount in **millions** of the reporting currency. Positive values
        indicate a source of cash while negative values indicate a use of cash.
    """

    return get_cash_flow_amount(category_name, fiscal_year)


@make_tool
def sum_cash_flows_tool(category_names: List[str], fiscal_year: int) -> float:
    """Return the rounded sum of several cash-flow categories for one year.

    Args:
        category_names: Collection of category names to aggregate.
        fiscal_year: Fiscal year whose figures should be summed.

    Returns:
        Aggregate cash-flow amount (in millions) rounded to one decimal place.
    """

    return sum_cash_flows(category_names, fiscal_year)


# The list of tools exposed to the LLM (order unimportant)
ALL_TOOLS = [
    list_available_fiscal_years_tool,
    list_cash_flow_classifications_tool,
    list_categories_for_year_tool,
    search_categories_tool,
    get_cash_flow_amount_tool,
    sum_cash_flows_tool,
]

# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=10,          # plenty for this task
        verbosity_level=20,    # include reasoning & tool-call traces
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the system prompt and persist both outputs."""

    parser = argparse.ArgumentParser(description="Run the cash-flow QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var also works)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning/tool-call trace")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)  # structured result from smolagents

    final_answer = run_result.output.strip()

    # 3️⃣  Prepare verbose payload for debugging / grading
    verbose_payload = {
        "output": run_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
        ],
    }

    # 4️⃣  Persist artefacts
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
