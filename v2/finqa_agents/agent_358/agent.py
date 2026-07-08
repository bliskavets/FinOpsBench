import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – `smolagents`
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install it via\n        `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – helper functions from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_plans,
    get_plan_id,
    list_asset_classes,
    get_asset_class_id,
    get_allocation_percent,
    calculate_percent_change,
    get_market_index_level,  # distraction / optional
)

# ---------------------------------------------------------------------------
# Tool wrappers – each decorated function becomes callable by the LLM.
# NOTE: *smolagents* requires Google-style "Args:" docstrings that describe
# every argument explicitly.  The previous version used NumPy style, which the
# parser did *not* understand, causing a DocstringParsingException.  We fix
# this below by rewriting the docstrings.
# ---------------------------------------------------------------------------


@_tool
def list_available_plans_tool() -> List[str]:
    """Return all pension / benefit plan names registered in the database.

    Returns
    -------
    List[str]
        Alphabetically-sorted list of plan names.
    """

    return list_available_plans()


@_tool
def get_plan_id_tool(plan_name: str) -> int:
    """Translate a human-readable plan name to its internal numeric ID.

    Args:
        plan_name: Exact plan name (case-insensitive) as returned by
            ``list_available_plans_tool``.

    Returns:
        The internal identifier of the requested plan.
    """

    return get_plan_id(plan_name)


@_tool
def list_asset_classes_tool(category: Optional[str] = None) -> List[str]:
    """List asset-class names available in the database.

    Args:
        category: If provided (e.g. ``"debt"`` or ``"equity"``), restrict the
            listing to classes whose *category* column matches the value
            (case-insensitive).  When *None* (default) no filtering is
            applied.

    Returns:
        Alphabetically-sorted asset-class names.
    """

    return list_asset_classes(category)


@_tool
def get_asset_class_id_tool(asset_name: str) -> int:
    """Convert an asset-class name to its numeric ID.

    Args:
        asset_name: Exact asset-class name (case-insensitive) as returned by
            ``list_asset_classes_tool``.

    Returns:
        Numeric identifier for the asset class.
    """

    return get_asset_class_id(asset_name)


@_tool
def get_allocation_percent_tool(plan_id: int, year: int, asset_class_id: int) -> float:
    """Retrieve the allocation percentage for a given (plan, year, asset class).

    Args:
        plan_id: Numeric plan identifier.
        year: Fiscal year (e.g. ``2018``).
        asset_class_id: Numeric asset-class identifier.

    Returns:
        Allocation expressed in whole-percent units (e.g. ``49.0``).
    """

    return get_allocation_percent(plan_id, year, asset_class_id)


@_tool
def calculate_percent_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change between *old_value* and *new_value*.

    Args:
        new_value: The newer / more recent value.
        old_value: The baseline value used as the denominator.

    Returns:
        Percent change calculated as ``(new − old) / old * 100``.
    """

    return calculate_percent_change(new_value, old_value)


# ---------------------------------------------------------------------------
# A *decoy* tool – not required for the optimal solution but present to add
# distraction.
# ---------------------------------------------------------------------------


@_tool
def get_market_index_level_tool(index_symbol: str, record_date: str) -> Optional[float]:
    """Return the closing level for a market index on the given date.

    This tool is intentionally **irrelevant** to the pension-plan question and
    exists solely to add noise.

    Args:
        index_symbol: Ticker symbol of the index (e.g. ``"SPX"``).
        record_date: ISO-formatted date ``YYYY-MM-DD``.

    Returns:
        Closing level if the record exists, otherwise ``None``.
    """

    return get_market_index_level(index_symbol, record_date)


# ---------------------------------------------------------------------------
# Agent factory – wires the tools to an OpenAI chat model via *smolagents*.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent prepared for execution.

    Args:
        model_name: Identifier of the chat model to use.
        api_key: API key recognised by the LLM provider.
        api_base: Alternative base URL for self-hosted or proxy endpoints.

    Returns:
        Ready-to-run ToolCallingAgent instance.
    """

    tool_objects = [
        list_available_plans_tool,
        get_plan_id_tool,
        list_asset_classes_tool,
        get_asset_class_id_tool,
        get_allocation_percent_tool,
        calculate_percent_change_tool,
        get_market_index_level_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – adheres to the interface described in the task spec.
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – script style
    parser = argparse.ArgumentParser(description="Run the debt-securities QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if required)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
