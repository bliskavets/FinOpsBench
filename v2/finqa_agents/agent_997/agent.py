import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation env provides smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (our augmented toolbox) ----------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    get_segment_id,
    list_fiscal_years,
    list_metric_names,
    resolve_metric_code,
    get_metric_value,
    calculate_average,
    get_segment_description,  # distraction – not required for the optimal path
)

###############################################################################
# Wrapper helpers – expose each Python function as a JSON-schema tool for the  #
# LLM.  smolagents expects **Google-style** docstrings with explicit "Args:"   #
# and "Returns:" sections for every parameter.                                 #
###############################################################################


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of all business segments in the database.

    Returns:
        List[str]: A list of segment names such as `["Aeronautics", "Missiles", ...]`.
    """
    return list_business_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a human-readable business segment name to its numeric ID.

    Args:
        segment_name (str): Exact name of a business segment, e.g. ``"Aeronautics"``.

    Returns:
        int: The internal ``segment_id`` for the requested segment.
    """
    return get_segment_id(segment_name)


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """List every fiscal year present in the data set.

    Returns:
        List[int]: Fiscal years such as ``[2011, 2012, 2013, ...]``.
    """
    return list_fiscal_years()


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return the human-readable names of all financial metrics.

    Returns:
        List[str]: Metric names, e.g. ``["Net sales (millions USD)", "Operating profit (millions USD)", ...]``.
    """
    return list_metric_names()


@_make_tool
def resolve_metric_code_tool(keyword: str) -> str:
    """Resolve a free-text keyword to its canonical ``metric_code``.

    Args:
        keyword (str): Sub-string of the desired metric name, e.g. ``"Operating profit"``.

    Returns:
        str: The matching metric code, e.g. ``"OPER_PROFIT"``.
    """
    return resolve_metric_code(keyword)


@_make_tool
def get_metric_value_tool(segment_id: int, year: int, metric_code: str) -> float:
    """Fetch a numeric value for a (segment, year, metric) combination.

    Args:
        segment_id (int): Business segment identifier.
        year (int): Fiscal year of interest.
        metric_code (str): Code of the metric to fetch, e.g. ``"OPER_PROFIT"``.

    Returns:
        float: The requested numeric value.
    """
    return get_metric_value(segment_id, year, metric_code)


@_make_tool
def calculate_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of supplied numbers (rounded to 1 decimal).

    Args:
        numbers (List[float]): A non-empty list of numeric values.

    Returns:
        float: The average rounded to a single decimal place.
    """
    return calculate_average(numbers)


# ——————————————————— Distraction / supplementary helper ————————————————————
@_make_tool
def get_segment_description_tool(segment_name: str) -> str:
    """Return the descriptive text for a business segment (not essential).

    Args:
        segment_name (str): Name of the business segment.

    Returns:
        str: The segment's description.
    """
    return get_segment_description(segment_name)


# Bundle every Tool object into a list for the agent -------------------------
_TOOLS = [
    list_business_segments_tool,
    get_segment_id_tool,
    list_fiscal_years_tool,
    list_metric_names_tool,
    resolve_metric_code_tool,
    get_metric_value_tool,
    calculate_average_tool,
    get_segment_description_tool,  # distraction
]


# ---------------------------------------------------------------------------
# Helper – instantiate a ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401
    """Create and configure a **smolagents** ToolCallingAgent.

    Args:
        model_name (str): Name of the OpenAI chat model (e.g. ``"gpt-3.5-turbo"``).
        api_key (Optional[str]): OpenAI API key, if required.
        api_base (Optional[str]): Alternative API base URL.

    Returns:
        ToolCallingAgent: A ready-to-use agent with our toolset.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=_TOOLS,
        model=model,
        max_steps=12,          # generous but bounded
        verbosity_level=1,     # minimal stdout – full trace saved separately
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist results to the specified files."""

    parser = argparse.ArgumentParser(description="Run the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File in which to write the agent's FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool usage")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system-prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent --------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist the concise final answer -------------------------------------
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist a verbose trace for debugging --------------------------------
    def _serialise(obj: Any):
        """Best-effort serialiser for objects returned by smolagents."""
        if hasattr(obj, "model_dump"):
            return obj.model_dump()
        return str(obj)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [_serialise(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()