import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    fetch_segment_id,
    get_segment_net_sales,
    get_consolidated_net_sales,
    compute_percentage,
)


# ---------------------------------------------------------------------------
# Wrapper functions decorated with `@tool` so smolagents can expose them to
# the language-model agent.  Each docstring **must** describe every argument —
# otherwise smolagents will raise a DocstringParsingException.
# ---------------------------------------------------------------------------

@_tool
def list_segments_tool(category: Optional[str] = None) -> List[str]:
    """Return the business-segment names, optionally filtered by *category*.

    Args:
        category (Optional[str]): If provided (e.g. "core_operations" or
            "ancillary"), only segments that belong to that category are
            returned.  When *None*, all segment names are listed.

    Returns:
        List[str]: A list of segment names sorted alphabetically.
    """
    return list_segments(category)


@_tool
def fetch_segment_id_tool(segment_name: str) -> int:
    """Return the integer *segment_id* for the given *segment_name*.

    Args:
        segment_name (str): The canonical name of the segment, for example
            "services_and_software".

    Returns:
        int: The numeric identifier of the segment in the database.
    """
    return fetch_segment_id(segment_name)


@_tool
def get_segment_net_sales_tool(year: int, segment_name: str) -> float:
    """Fetch the Net Sales (in millions) for *segment_name* in *year*.

    Args:
        year (int): Fiscal year, e.g. 2017.
        segment_name (str): Segment whose Net Sales are requested.

    Returns:
        float: Net Sales amount expressed in millions of currency units.
    """
    return get_segment_net_sales(year, segment_name)


@_tool
def get_consolidated_net_sales_tool(year: int, include_ancillary: bool = False) -> float:
    """Return the consolidated Net Sales for the specified *year*.

    Args:
        year (int): Fiscal year, e.g. 2017.
        include_ancillary (bool, optional): When *False* (default), the tool
            returns the official consolidated figure stored in the database.
            When *True*, the value is recomputed by summing all segments —
            including ancillary ones — which may lead to a higher number.

    Returns:
        float: Consolidated Net Sales in millions.
    """
    return get_consolidated_net_sales(year, include_ancillary)


@_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute *numerator / denominator* as a percentage string.

    Args:
        numerator (float): Numerator of the fraction.
        denominator (float): Denominator of the fraction (must be non-zero).
        decimals (int, optional): Number of decimal places to round to;
            defaults to 1.

    Returns:
        str: A formatted percentage such as "29.3%".
    """
    return compute_percentage(numerator, denominator, decimals)


# All tool objects given to the agent
TOOLS = [
    list_segments_tool,
    fetch_segment_id_tool,
    get_segment_net_sales_tool,
    get_consolidated_net_sales_tool,
    compute_percentage_tool,
]


# ---------------------------------------------------------------------------
# Helper that instantiates a ToolCallingAgent bound to our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* configured with our tools.

    Args:
        model_name (str): The chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the LLM provider.
        api_base (Optional[str]): Optional override for the provider's base URL.

    Returns:
        ToolCallingAgent: An agent ready to run with the supplied LLM.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=2,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt txt file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with detailed run information")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the provider")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and run it
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
