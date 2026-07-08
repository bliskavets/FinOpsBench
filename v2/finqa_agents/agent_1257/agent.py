import argparse
import json
from pathlib import Path
from typing import List, Union, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – lightweight LLM-with-tools framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – present in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with\n"
        "   pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions (the actual logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    get_segment_id,
    list_metric_types,
    get_metric_type_id,
    list_years_for_segment,
    get_metric_value,
    compute_average,
)

###############################################################################
# Tool wrappers – each underlying function is wrapped so that the LLM can call
# it via the ToolCallingAgent interface.  The @_make_tool decorator from
# smolagents converts the function & its docstring into the JSON schema the
# framework needs.  **Every argument must be documented in the docstring** so
# that the schema generator does not throw.
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all business segment names in alphabetical order."""

    return list_segments()


@_make_tool
def get_segment_id_tool(name: str) -> int:
    """Return the internal numeric identifier for a business segment.

    Args:
        name: The exact name of the business segment (e.g., "Space Systems").

    Returns:
        The surrogate key (segment_id) used inside the database.
    """

    return get_segment_id(name)


@_make_tool
def list_metric_types_tool() -> List[str]:
    """Return all available financial metric type names in alphabetical order."""

    return list_metric_types()


@_make_tool
def get_metric_type_id_tool(metric_name: str) -> int:
    """Return the internal numeric identifier for a financial metric.

    Args:
        metric_name: Name of the metric (e.g., "operating_profit").

    Returns:
        The surrogate key (metric_type_id) for the requested metric.
    """

    return get_metric_type_id(metric_name)


@_make_tool
def list_years_for_segment_tool(segment_name: str) -> List[int]:
    """List every fiscal year that has *any* metric recorded for the segment.

    Args:
        segment_name: The business segment's name of interest.

    Returns:
        A sorted list of four-digit years (ints).
    """

    return list_years_for_segment(segment_name)


@_make_tool
def get_metric_value_tool(segment_id: int, metric_type_id: int, year: int) -> float:
    """Retrieve a specific metric value.

    Args:
        segment_id: Numeric ID for the business segment (from get_segment_id).
        metric_type_id: Numeric ID for the metric (from get_metric_type_id).
        year: Four-digit fiscal year (e.g., 2013).

    Returns:
        The metric value as stored in the database (usually a float).
    """

    return get_metric_value(segment_id, metric_type_id, year)


@_make_tool
def compute_average_tool(numbers: List[Union[int, float]]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        numbers: A non-empty list of numeric values.

    Returns:
        The arithmetic mean (float).
    """

    return compute_average(numbers)


###############################################################################
# A couple of *distractor* tools – not required for the optimal reasoning path
###############################################################################


@_make_tool
def echo_text_tool(text: str) -> str:
    """Echo the input text verbatim.

    Args:
        text: Any string to echo back.

    Returns:
        The same text string – purely a distraction utility.
    """

    return text


@_make_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Add two numbers together (simple arithmetic helper / distraction).

    Args:
        a: First numeric addend.
        b: Second numeric addend.

    Returns:
        The sum *a + b*.
    """

    return a + b


# ---------------------------------------------------------------------------
# Helper to assemble a ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and configure the LLM agent with access to all declared tools."""

    tool_objects = [
        list_segments_tool,
        get_segment_id_tool,
        list_metric_types_tool,
        get_metric_type_id_tool,
        list_years_for_segment_tool,
        get_metric_value_tool,
        compute_average_tool,
        echo_text_tool,      # purely distractive
        add_numbers_tool,    # purely distractive
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,           # generous step budget
        verbosity_level=20,     # capture rich reasoning traces
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – complies with the harness spec in the instructions
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI-compatible chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the API endpoint")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the full reasoning & tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Initialize and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # Depending on smolagents version, `run` may return str or an object
    if isinstance(agent_result, str):
        final_answer = agent_result.strip()
        messages_repr = ""
    else:
        final_answer = str(agent_result.output).strip()
        messages_repr = str(agent_result.messages)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": messages_repr,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
