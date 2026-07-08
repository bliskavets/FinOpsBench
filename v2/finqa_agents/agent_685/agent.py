import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (provided in the evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError("The `smolagents` package is required. Install with `pip install smolagents`."
                      ) from exc

# ---------------------------------------------------------------------------
# Domain-specific core functions (augmented toolset for this task)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_acquisitions,
    filter_by_year_and_class,
    get_inflow_amount_for_acquisition,
    compare_numbers,
    sum_values,
    list_asset_classes,
    get_outflow_total_for_year,
)

# ---------------------------------------------------------------------------
# Tool wrappers – each must have fully-specified Google-style docstrings so
# that *smolagents* can auto-generate JSON schemas for function calling.
# ---------------------------------------------------------------------------


@_make_tool
def search_acquisitions_tool(keyword: str) -> List[int]:
    """Find acquisition IDs whose text mentions a *keyword*.

    Args:
        keyword (str): Case-insensitive keyword to look for in an acquisition’s
            *description*, *counter-party* or *label*.

    Returns:
        List[int]: A list of matching acquisition IDs (may be empty).
    """
    return search_acquisitions(keyword)


@_make_tool
def filter_by_year_and_class_tool(acquisition_ids: List[int], year: int, asset_class: str) -> List[int]:
    """Filter a list of acquisitions by fiscal year and asset class.

    Args:
        acquisition_ids (List[int]): Candidate acquisition IDs to consider.
        year (int): Fiscal year that the acquisition must match (e.g., ``2014``).
        asset_class (str): Asset-class name that the acquisition must belong to
            (case-insensitive match, e.g., ``"Fixed Income"``).

    Returns:
        List[int]: IDs from *acquisition_ids* that satisfy both criteria (order
        preserved).
    """
    return filter_by_year_and_class(acquisition_ids, year, asset_class)


@_make_tool
def get_inflow_amount_for_acquisition_tool(acquisition_id: int) -> float:
    """Return the total inflow amount for an acquisition.

    Args:
        acquisition_id (int): Primary-key ID of the acquisition.

    Returns:
        float: Sum of *inflow* amounts (in USD billions) linked to the
        acquisition.
    """
    return get_inflow_amount_for_acquisition(acquisition_id)


@_make_tool
def compare_numbers_tool(a: float, b: float, operator: str = ">") -> bool:
    """Compare two numbers with a specified operator.

    Args:
        a (float): First numeric operand.
        b (float): Second numeric operand.
        operator (str, optional): Comparison operator – one of ``">"``,
            ``"<"``, ``">="``, ``"<="``, ``"=="``, ``"!="``. Defaults to
            ``">"``.

    Returns:
        bool: Result of the comparison ``a <operator> b``.
    """
    return compare_numbers(a, b, operator)


# --- supplementary / distraction tools ------------------------------------


@_make_tool
def sum_values_tool(values: List[float]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values (List[float]): Numbers to add.

    Returns:
        float: The sum of the values.
    """
    return sum_values(values)


@_make_tool
def list_asset_classes_tool() -> List[str]:
    """List all asset-class names present in the database.

    Returns:
        List[str]: Asset-class names sorted alphabetically.
    """
    return list_asset_classes()


@_make_tool
def get_outflow_total_for_year_tool(asset_class: str, year: int) -> float:
    """Return total outflows for a given asset class and year.

    Args:
        asset_class (str): Name of the asset class (case-insensitive).
        year (int): Fiscal year to aggregate (e.g., ``2014``).

    Returns:
        float: Cumulative outflow magnitude (USD billions). Returns ``0.0`` if
        none.
    """
    return get_outflow_total_for_year(asset_class, year)


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and configure a *smolagents* ``ToolCallingAgent``.

    Args:
        model_name (str, optional): OpenAI chat-model ID. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str], optional): API key if required. Defaults to
            ``None`` (environment variable lookup inside OpenAIModel).
        api_base (Optional[str], optional): Alternative API base URL. Defaults
            to ``None``.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    tool_objects: List[Tool] = [
        search_acquisitions_tool,
        filter_by_year_and_class_tool,
        get_inflow_amount_for_acquisition_tool,
        compare_numbers_tool,
        sum_values_tool,
        list_asset_classes_tool,
        get_outflow_total_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean during automated grading
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Marshal message objects into JSON-serialisable form
    messages_serialised = []
    for m in agent_result.messages:
        # The Message class implements .dict() in smolagents; fall back to str
        try:
            messages_serialised.append(m.dict())  # type: ignore[attr-defined]
        except AttributeError:
            messages_serialised.append(str(m))

    Path(args.output_verbose).write_text(
        json.dumps({"output": final_answer, "messages": messages_serialised}, indent=2)
    )


if __name__ == "__main__":
    main()
