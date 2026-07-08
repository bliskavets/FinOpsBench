import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' package must be installed in the execution "
        "environment.  Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (DB abstractions)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_acquisitions,
    get_acquisition_id,
    get_financial_metric_value,
    list_all_asset_categories,
    get_category_id,
    get_allocation_amount,
    list_categories_for_acquisition,
    # Distractor helpers – intentionally exposed as tools as well
    get_average_allocation_for_category,
    get_most_recent_acquisition,
)

# ---------------------------------------------------------------------------
# Wrap every Python helper in a JSON-schema compliant *tool* for smolagents.
# Each docstring **must** describe every parameter and the return value, so
# that smolagents can auto-generate a correct JSON schema.
# ---------------------------------------------------------------------------


@_tool
def list_available_acquisitions_tool() -> List[str]:
    """Return the names of all recorded acquisitions (alphabetical order).

    Returns:
        List[str]: A list with the acquisition names sorted alphabetically.
    """
    return list_available_acquisitions()


@_tool
def get_acquisition_id_tool(acquisition_name: str) -> Optional[int]:
    """Look up the internal identifier for an acquisition.

    Args:
        acquisition_name (str): The human-readable name of the acquisition. The
            comparison is case-insensitive.

    Returns:
        Optional[int]: The internal ID (integer) if the acquisition exists; otherwise ``None``.
    """
    return get_acquisition_id(acquisition_name)


@_tool
def get_financial_metric_value_tool(acq_id: int, metric_name: str) -> Optional[float]:
    """Fetch the numeric value of a financial metric for a given acquisition.

    Args:
        acq_id (int): Internal identifier of the acquisition returned by
            ``get_acquisition_id_tool``.
        metric_name (str): The name of the financial metric to retrieve, e.g.
            "total assets acquired".  Comparison is case-insensitive.

    Returns:
        Optional[float]: The metric value if found, or ``None`` when the metric
        does not exist for the specified acquisition.
    """
    return get_financial_metric_value(acq_id, metric_name)


@_tool
def list_all_asset_categories_tool() -> List[str]:
    """Return the master list of asset category names.

    Returns:
        List[str]: Asset category names sorted alphabetically.
    """
    return list_all_asset_categories()


@_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Resolve an asset category name to its internal identifier.

    Args:
        category_name (str): Asset category label (case-insensitive).

    Returns:
        Optional[int]: Category ID if the category exists, otherwise ``None``.
    """
    return get_category_id(category_name)


@_tool
def get_allocation_amount_tool(acq_id: int, cat_id: int) -> Optional[float]:
    """Return the amount allocated to a category within a specific acquisition.

    Args:
        acq_id (int): Internal acquisition identifier.
        cat_id (int): Internal category identifier.

    Returns:
        Optional[float]: Allocation amount (same monetary units as stored in
        the DB) or ``None`` if no allocation exists for the pair.
    """
    return get_allocation_amount(acq_id, cat_id)


@_tool
def list_categories_for_acquisition_tool(acq_id: int) -> List[str]:
    """List all asset categories that have allocations for the acquisition.

    Args:
        acq_id (int): Internal acquisition identifier.

    Returns:
        List[str]: Category names sorted alphabetically.
    """
    return list_categories_for_acquisition(acq_id)


# --------------------------- Distractor tools -----------------------------


@_tool
def get_average_allocation_for_category_tool(category_name: str) -> Optional[float]:
    """Return the *average* allocation across all acquisitions for a category.

    Args:
        category_name (str): Asset category to analyse (case-insensitive).

    Returns:
        Optional[float]: Average allocation amount, or ``None`` if no data is
        available for that category.
    """
    return get_average_allocation_for_category(category_name)


@_tool
def get_most_recent_acquisition_tool() -> Optional[str]:
    """Return the name of the most recently dated acquisition in the DB.

    Returns:
        Optional[str]: Acquisition name, or ``None`` if the database is empty.
    """
    return get_most_recent_acquisition()


# ---------------------------------------------------------------------------
# Utility – construct the ToolCallingAgent wired to our freshly wrapped tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a smolagents ``ToolCallingAgent`` with all available tools.

    Args:
        model_name (str, optional): Identifier of the chat-model to use.
        api_key (str, optional): API key for the model provider.
        api_base (str, optional): Alternative API base URL (if any).

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tools = [
        list_available_acquisitions_tool,
        get_acquisition_id_tool,
        get_financial_metric_value_tool,
        list_all_asset_categories_tool,
        get_category_id_tool,
        get_allocation_amount_tool,
        list_categories_for_acquisition_tool,
        # Distractors
        get_average_allocation_for_category_tool,
        get_most_recent_acquisition_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent and persist outputs
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the agent with the provided system prompt file.

    The script writes two artefacts:
        1. ``--output`` – the *final* answer string produced by the agent.
        2. ``--output_verbose`` – a JSON document with the final answer and the
           full sequence of messages/tool calls for debugging.
    """

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing full agent reasoning & tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required).")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs – strip to avoid accidental whitespace mismatches
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "final_answer": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
