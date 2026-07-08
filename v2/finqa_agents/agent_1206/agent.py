import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_supported_companies,
    list_years_with_fx_data,
    list_fx_categories,
    get_fx_amount,
    sum_fx_amounts_by_category,
    compute_change,
)

###############################################################################
#  Wrap every callable with the `@tool` decorator so the LLM can invoke them  #
###############################################################################


@_make_tool
def list_supported_companies_tool() -> List[str]:
    """Return all company / segment names that have FX data recorded.

    Returns:
        A list of entity names sorted alphabetically.
    """

    return list_supported_companies()


@_make_tool
def list_years_with_fx_data_tool(company: str, category: str = "direct") -> List[int]:
    """List the calendar years for which FX data exist for a given company.

    Args:
        company: Company or segment name (case-insensitive).
        category: FX category to filter on (defaults to "direct").

    Returns:
        A list of integer calendar years (e.g. `[2014, 2015]`).
    """

    return list_years_with_fx_data(company, category)


@_make_tool
def list_fx_categories_tool(company: str, year: int) -> List[str]:
    """Show which FX categories are recorded for *company* in *year*.

    Args:
        company: Company or segment name.
        year: Calendar year of interest.

    Returns:
        List of category strings (e.g. `["direct", "derivative"]`).
    """

    return list_fx_categories(company, year)


@_make_tool
def get_fx_amount_tool(company: str, year: int, category: str = "direct") -> int:
    """Return the FX gain (+) or loss (–) in millions for a given record.

    Args:
        company: Company or segment name.
        year: Calendar year.
        category: FX category (default "direct").

    Returns:
        Signed integer amount expressed in millions of USD.
    """

    return get_fx_amount(company, year, category)


@_make_tool
def sum_fx_amounts_by_category_tool(company: str, year: int, categories: List[str]) -> int:
    """Aggregate FX amounts across several categories for *company*/*year*.

    Args:
        company: Company or segment name.
        year: Calendar year.
        categories: List of FX categories whose values should be summed.

    Returns:
        Signed integer representing the combined amount in millions.
    """

    return sum_fx_amounts_by_category(company, year, categories)


@_make_tool
def compute_change_tool(value_from: int, value_to: int) -> int:
    """Compute an arithmetic change between two values.

    Args:
        value_from: Starting amount (in millions).
        value_to:   Ending amount (in millions).

    Returns:
        `value_to − value_from` expressed in millions.
    """

    return compute_change(value_from, value_to)


# ---------------------------------------------------------------------------
# Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to the finance-analysis tools."""

    tool_objects = [
        list_supported_companies_tool,
        list_years_with_fx_data_tool,
        list_fx_categories_tool,
        get_fx_amount_tool,
        sum_fx_amounts_by_category_tool,
        compute_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # ensures messages + tool calls captured
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood preferred for CLIs
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the FX-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent reasoning / tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider (if applicable)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (for Azure/OpenAI-compatible endpoints)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialize messages for debugging; fall back to `str()` if objects lack __dict__
    serializable_messages = []
    for m in agent_result.messages:
        try:
            serializable_messages.append(m.__dict__)
        except AttributeError:
            serializable_messages.append(str(m))

    verbose_payload = {
        "final_answer": final_answer,
        "messages": serializable_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
