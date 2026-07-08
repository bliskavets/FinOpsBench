import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# third-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the eval image must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# domain-specific callables coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    list_metrics_for_segment,
    get_metric_value,
    add_numbers,
    calculate_percentage,
    get_random_financial_fact,
)

# ---------------------------------------------------------------------------
# wrap Python callables as smolagents tools (docstrings MUST document arguments)
# ---------------------------------------------------------------------------
@make_tool
def list_available_segments_tool() -> List[str]:
    """Return all segment names currently stored in the synthetic database.

    Returns:
        List[str]: A list with one element per segment, e.g. ["Consolidated", "Asia", ...].
    """
    return list_available_segments()


@make_tool
def list_metrics_for_segment_tool(segment_name: str) -> List[str]:
    """List every metric recorded for *segment_name*.

    Args:
        segment_name (str): Human-readable segment label such as "Consolidated".

    Returns:
        List[str]: All distinct metric names for that segment (e.g. ["net_income", "ebitda", ...]).
    """
    return list_metrics_for_segment(segment_name)


@make_tool
def get_metric_value_tool(segment_name: str, year: int, metric_name: str) -> float:
    """Fetch a single numeric metric value (in millions).

    Args:
        segment_name (str): Segment to query, e.g. "Consolidated".
        year (int): Fiscal year (e.g. 2013).
        metric_name (str): Metric identifier, e.g. "net_income".

    Returns:
        float: The requested amount measured in *millions* of USD.
    """
    return get_metric_value(segment_name, year, metric_name)


@make_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Return the arithmetic sum of *a* and *b*.

    Args:
        a (float): First addend.
        b (float): Second addend.

    Returns:
        float: a + b.
    """
    return add_numbers(a, b)


@make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> float:
    """Compute (numerator / denominator) * 100.

    Args:
        numerator (float): Value in the numerator.
        denominator (float): Value in the denominator; must be non-zero.

    Returns:
        float: Percentage representation of the ratio.
    """
    return calculate_percentage(numerator, denominator)


@make_tool
def get_random_financial_fact_tool(segment_name: str, year: int) -> str:
    """Return a random financial fact (mostly a distraction).

    Args:
        segment_name (str): Segment to sample from.
        year (int): Fiscal year.

    Returns:
        str: A whimsical sentence with a randomly chosen metric value.
    """
    return get_random_financial_fact(segment_name, year)


ALL_TOOLS = [
    list_available_segments_tool,
    list_metrics_for_segment_tool,
    get_metric_value_tool,
    add_numbers_tool,
    calculate_percentage_tool,
    get_random_financial_fact_tool,
]

# ---------------------------------------------------------------------------
# helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning chain in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # smolagents.AgentResult
    final_answer: str = result.output

    # 3️⃣  persist outputs
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()