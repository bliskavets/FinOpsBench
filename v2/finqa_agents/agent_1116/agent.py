import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent  # type: ignore
from smolagents.tools import tool as make_tool  # decorator

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_commodity_revenues,
    list_route_miles_by_segment,
    sum_numbers,
    millions_to_dollars,
    list_companies,
    get_operating_income,
)

# ---------------------------------------------------------------------------
# Wrapped tool functions – smolagents needs proper docstrings containing *all*
# argument descriptions in order to auto-generate the JSON schema.  Omitting a
# parameter description triggers a DocstringParsingException, which is exactly
# what we saw in the previous run.  Each tool below therefore documents every
# argument explicitly.
# ---------------------------------------------------------------------------


@make_tool
def list_commodity_revenues_tool(company_name: str, year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """Return freight revenues for every commodity group.

    Args:
        company_name: Name of the rail company (for example, "Union Pacific").
        year: Calendar year of interest (for example, 2009).

    Returns:
        A list of ``(commodity, revenue_millions)`` tuples.
    """
    return list_commodity_revenues(company_name, year)


@make_tool
def list_route_miles_by_segment_tool(company_name: str, year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """Return route-mile counts for each operating segment.

    Args:
        company_name: Name of the rail company.
        year: Calendar year of interest.

    Returns:
        A list of ``(segment_name, miles)`` tuples.
    """
    return list_route_miles_by_segment(company_name, year)


@make_tool
def sum_numbers_tool(numbers: List[int]) -> int:  # type: ignore[override]
    """Return the arithmetic sum of a collection of integers.

    Args:
        numbers: A JSON array of integers that will be added together.

    Returns:
        The sum of all integers in *numbers*.
    """
    return sum_numbers(numbers)


@make_tool
def millions_to_dollars_tool(amount_millions: int) -> int:  # noqa: D401
    """Convert an amount from millions of USD to plain USD.

    Args:
        amount_millions: Monetary figure expressed in *millions* of dollars.

    Returns:
        The amount converted to plain U.S. dollars.
    """
    return millions_to_dollars(amount_millions)


# --------------------------  Optional / noise tools  -------------------------


@make_tool
def list_companies_tool() -> List[str]:  # noqa: D401
    """List every rail company present in the finance database.

    Returns:
        A list of rail-company names.
    """
    return list_companies()


@make_tool
def get_operating_income_tool(company_name: str, year: int) -> int:  # noqa: D401
    """Attempt to fetch operating income (always raises).

    Args:
        company_name: Name of the rail company.
        year: Calendar year for which the operating income is requested.

    Returns:
        This function always raises *NotImplementedError* because the dataset
        does not include operating-income information.  It is provided solely
        as a distractor tool.
    """
    # Will raise by design; keeps behaviour unchanged while satisfying schema
    return get_operating_income(company_name, year)


# ---------------------------------------------------------------------------
# Helper that instantiates the ToolCallingAgent wired to our tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a smolagents *ToolCallingAgent* configured for QA."""

    tool_objects: List[Tool] = [
        list_commodity_revenues_tool,
        list_route_miles_by_segment_tool,
        sum_numbers_tool,
        millions_to_dollars_tool,
        list_companies_tool,
        get_operating_income_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=0,  # reasoning captured in "output_verbose" JSON file
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent given a system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the Union-Pacific QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)  # AgentResult from smolagents

    final_answer = str(agent_result.output).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
