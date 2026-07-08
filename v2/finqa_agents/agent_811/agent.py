import argparse
import json
from pathlib import Path
from typing import Any, List, Dict, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency (present in evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_segment_id,
    find_asset_category_id,
    get_useful_life_years,
    compute_absolute_difference,
    list_all_segments,
    get_recent_financials,
)

###############################################################################
# Wrap helpers with @tool so the LLM can invoke them.
# NOTE: *Every* parameter must be documented in the docstring so that
#       `smolagents` can generate a JSON schema for the function.
###############################################################################


@make_tool
def find_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Return the internal numeric ID for a reporting segment.

    Args:
        segment_name: Name of the reporting segment (for example, "Primary Metals").

    Returns:
        The integer ID that uniquely identifies the requested segment in the
        internal database.
    """

    return find_segment_id(segment_name)


@make_tool
def find_asset_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal numeric ID for an asset category.

    Args:
        category_name: Asset category name (e.g., "software" or
            "other_intangible_assets").  Case-insensitive.

    Returns:
        The integer ID that uniquely identifies the requested asset category in
        the internal database.
    """

    return find_asset_category_id(category_name)


@make_tool
def get_useful_life_years_tool(segment_id: int, category_id: int) -> int:  # noqa: D401
    """Fetch the weighted-average useful life for a (segment, category) pair.

    Args:
        segment_id: The numeric ID of the reporting segment, obtained via
            ``find_segment_id_tool``.
        category_id: The numeric ID of the asset category, obtained via
            ``find_asset_category_id_tool``.

    Returns:
        The weighted-average useful life expressed in whole years (integer).
    """

    return get_useful_life_years(segment_id, category_id)


@make_tool
def compute_absolute_difference_tool(value1: int, value2: int) -> int:  # noqa: D401
    """Compute the absolute difference between two integer values.

    Args:
        value1: First integer.
        value2: Second integer.

    Returns:
        The absolute value of *value1 − value2*.
    """

    return compute_absolute_difference(value1, value2)

###############################################################################
# Extra / distractor tools (not required for the optimal reasoning path)
###############################################################################


@make_tool
def list_all_segments_tool() -> List[str]:  # noqa: D401
    """List all segment names stored in the database.

    Returns:
        A list of strings where each string is the name of a reporting segment.
    """

    return list_all_segments()


@make_tool
def get_recent_financials_tool(segment_name: str) -> Dict[str, Any]:  # noqa: D401
    """Return one recent year of revenue and profit for a segment.

    Args:
        segment_name: Name of the reporting segment.

    Returns:
        A dictionary with keys ``fiscal_year``, ``revenue``, and ``profit``.
        This information is *not* needed to answer the current question and
        exists only to add noise.
    """

    return get_recent_financials(segment_name)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent wired with the wrapped tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ``ToolCallingAgent`` instance.

    Args:
        model_name: Identifier of the chat model to use (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider (if required).
        api_base: Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` ready to run with our tools.
    """

    wrapped_tools = [
        find_segment_id_tool,
        find_asset_category_id_tool,
        get_useful_life_years_tool,
        compute_absolute_difference_tool,
        # Distractors
        list_all_segments_tool,
        get_recent_financials_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=wrapped_tools,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility: convert arbitrary objects to JSON-serialisable structures
# ---------------------------------------------------------------------------

def _to_json_serialisable(obj: Any) -> Any:  # noqa: D401
    """Recursively convert *obj* into something JSON serialisable."""

    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, list):
        return [_to_json_serialisable(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _to_json_serialisable(v) for k, v in obj.items()}
    # Fallback – use ``str`` representation for unknown objects
    return str(obj)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Execute the agent and persist its answer + reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to invoke")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract answer & trace depending on return type
    if isinstance(result, str):  # Should not happen with return_full_result=True, but be safe
        final_answer = result.strip()
        trace_data: List[Any] = []
    else:
        final_answer = str(result.output).strip()
        trace_data = _to_json_serialisable(result.messages)  # type: ignore[attr-defined]

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps({"answer": final_answer, "trace": trace_data}, indent=2))


if __name__ == "__main__":
    main()
