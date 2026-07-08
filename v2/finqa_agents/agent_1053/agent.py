import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# 1. External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # decorator that wraps a python fn into a Tool obj
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as e:  # pragma: no cover – environment must have smolagents installed
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with\n        `pip install smolagents` before running this script."
    ) from e

# ---------------------------------------------------------------------------
# 2. Domain-specific primitive functions coming from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    quarterly_interest_component,
    distinct_components,
    yearly_interest_expense,
)

###############################################################################
# 3. Wrap each primitive in a Tool object that smolagents can call
###############################################################################

@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year that is present in the database (newest → oldest)."""
    return list_fiscal_years()


@_make_tool
def quarterly_interest_component_tool(year: int, component: str) -> List[Tuple[int, float]]:
    """For the given *year* and *component* return the four quarterly amounts.

    Args:
        year: Fiscal year, e.g. 2015
        component: Component name such as "interest_incurred" or "capitalized_interest"
    Returns:
        List of (quarter_number, amount) tuples ordered by quarter.
    """
    return quarterly_interest_component(year, component)


@_make_tool
def distinct_components_tool() -> List[str]:
    """List every distinct component name available in the quarterly data."""
    return distinct_components()


@_make_tool
def yearly_interest_expense_tool(year: int) -> float:
    """Return the pre-aggregated yearly total for *interest expense* (distractor).

    Args:
        year: Fiscal year (e.g. 2014)
    Returns:
        Amount of interest expense for that year (float).
    """
    return yearly_interest_expense(year)


###############################################################################
# 4. Helper to assemble the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our four financial tools."""

    tool_objects = [
        list_fiscal_years_tool,
        quarterly_interest_component_tool,
        distinct_components_tool,
        yearly_interest_expense_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=1,  # keep agent reasoning in verbose output only
        return_full_result=True,
    )
    return agent


###############################################################################
# 5. CLI entry-point – run the agent and persist answers
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent using smolagents")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier for OpenAIModel")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "output": final_answer.strip(),
        "messages": [str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
