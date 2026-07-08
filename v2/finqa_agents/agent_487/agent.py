import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator that builds JSON schema from docstring
except ImportError as exc:  # pragma: no cover – the evaluation environment must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic tools (implemented earlier)
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_quarterly_revenue,
    aggregate_revenue,
    compute_percentage,
    list_business_segments,
    fetch_fx_rate,
)

# ---------------------------------------------------------------------------
#   Helper wrappers – they expose the pure-python functions above as LLM tools.
#   IMPORTANT: the smolagents `@tool` decorator parses the docstring to build
#              a JSON schema.  Therefore every parameter **must** be documented
#              in the docstring’s Args: section.  The previous version missed
#              that which triggered a DocstringParsingException.
# ---------------------------------------------------------------------------


@tool
def fetch_quarterly_revenue_tool(segment_name: str, year: int) -> dict:  # noqa: D401
    """Retrieve quarterly revenue for a business segment.

    Args:
        segment_name: Name of the segment (e.g. "treasury services"). Case-insensitive.
        year: Four-digit fiscal year (e.g. 2003).

    Returns:
        A dict that maps quarter numbers (1-4) to revenue figures in **USD millions**.
    """
    return fetch_quarterly_revenue(segment_name, year)


@tool
def aggregate_revenue_tool(quarterly_data: dict) -> float:  # noqa: D401
    """Sum the quarterly figures into an annual value.

    Args:
        quarterly_data: A mapping {quarter: revenue_mln} typically obtained from
            ``fetch_quarterly_revenue_tool``.

    Returns:
        The annual revenue in USD millions.
    """
    return aggregate_revenue(quarterly_data)


@tool
def compute_percentage_tool(part_value: float, whole_value: float, decimals: int = 1) -> str:  # noqa: D401
    """Compute *part_value* as a percentage of *whole_value*.

    Args:
        part_value: Numerator of the percentage calculation.
        whole_value: Denominator of the percentage calculation.
        decimals: Number of decimal places to round the result to (default **1**).

    Returns:
        A string such as "48.3%" containing the formatted percentage.
    """
    return compute_percentage(part_value, whole_value, decimals)


@tool
def list_business_segments_tool(year: int = None) -> List[str]:  # noqa: D401
    """List all individual business segments in the dataset.

    Args:
        year: Optional fiscal year to filter the list.  If omitted, all years
            are considered.

    Returns:
        A list of segment names (strings).
    """
    return list_business_segments(year)


@tool
def fetch_fx_rate_tool(currency: str, year: int) -> float:  # noqa: D401
    """Fetch the year-average FX rate to USD (noise / distraction tool).

    Args:
        currency: ISO currency code, e.g. "EUR".
        year: Four-digit fiscal year.

    Returns:
        The average FX rate (unit: *currency* per USD).
    """
    return fetch_fx_rate(currency, year)


# ---------------------------------------------------------------------------
# Factory that wires the tools to a ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure the ToolCallingAgent.

    Args:
        model_name: OpenAI-compatible chat model ID (e.g. "gpt-3.5-turbo-0613").
        api_key: Provider API key.
        api_base: Optional custom endpoint.

    Returns:
        A ready-to-use ToolCallingAgent instance.
    """

    tool_objects = [
        fetch_quarterly_revenue_tool,
        aggregate_revenue_tool,
        compute_percentage_tool,
        list_business_segments_tool,
        fetch_fx_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,        # generous budget for reasoning/tool usage
        verbosity_level=20,  # include chain-of-thought & tool traces in verbose log
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple CLI wrapper
    """Run the agent with a system prompt and store both concise & verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the JPM-TSS percentage agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model ID")
    parser.add_argument("--api_key", default=None, help="OpenAI / compatible API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(agent_run_result.output).strip())

    verbose_payload = {
        "output": str(agent_run_result.output),
        "messages": [str(m) for m in getattr(agent_run_result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()