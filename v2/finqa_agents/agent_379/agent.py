import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# third-party deps (present in the evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# domain-specific helper functions from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions,
    get_acquisition_id_by_target,
    list_asset_line_items,
    get_asset_amount_for_acquisition,
    filter_positive_assets,
    sum_amounts,
    calculate_percentage,
)

###############################################################################
# 🛠️  Wrap each helper with `@tool` so the LLM can call it via function-calling
###############################################################################


@_tool
def list_acquisitions_tool() -> List[Dict]:
    """Return every recorded acquisition.

    Returns:
        List[dict]: Each dict contains the following keys:
            • id (int)               – primary-key id in the DB.
            • target_name (str)      – name of the acquired company.
            • acquisition_date (str) – ISO date string, e.g. "2004-04-01".
    """
    rows = list_acquisitions()
    return [
        {"id": rid, "target_name": name, "acquisition_date": date}
        for rid, name, date in rows
    ]


@_tool
def get_acquisition_id_by_target_tool(target_name: str) -> int:
    """Look up an acquisition id by its *target_name*.

    Args:
        target_name (str): The exact company name as recorded in the database
            (case-insensitive match).

    Returns:
        int: The internal id of the acquisition.
    """
    return get_acquisition_id_by_target(target_name)


@_tool
def list_asset_line_items_tool(
    acquisition_id: int,
    *,
    include_negatives: bool = True,
) -> List[Dict]:
    """Return all asset line-items for a single acquisition.

    Args:
        acquisition_id (int): The id obtained from ``get_acquisition_id_by_target_tool``.
        include_negatives (bool, optional): When *False* the returned list will
            exclude negative amounts (liabilities). Defaults to *True*.

    Returns:
        List[dict]: Each dict has keys ``name`` (str) and ``amount`` (float, thousands).
    """
    rows = list_asset_line_items(acquisition_id, include_negatives)
    return [{"name": n, "amount": a} for n, a in rows]


@_tool
def get_asset_amount_for_acquisition_tool(acquisition_id: int, asset_name: str) -> float:
    """Return the numeric amount (in thousands) for one line-item.

    Args:
        acquisition_id (int): Id of the acquisition holding the line-item.
        asset_name (str): Exact label of the asset or liability (case-insensitive).

    Returns:
        float: The stored amount, negative values represent liabilities.
    """
    return get_asset_amount_for_acquisition(acquisition_id, asset_name)


@_tool
def filter_positive_assets_tool(asset_items: List[Dict]) -> List[Dict]:
    """Filter a list of asset dictionaries, keeping only those with positive amounts.

    Args:
        asset_items (List[dict]): Each element must contain ``name`` (str) and
            ``amount`` (float) keys.

    Returns:
        List[dict]: Sub-list where ``amount`` > 0.
    """
    tuples = [(d["name"], float(d["amount"])) for d in asset_items]
    filtered = filter_positive_assets(tuples)
    return [{"name": n, "amount": a} for n, a in filtered]


@_tool
def sum_amounts_tool(values: List[float]) -> float:
    """Return the arithmetic sum of numeric values.

    Args:
        values (List[float]): Sequence of numbers to be added.

    Returns:
        float: Sum of the input values.
    """
    return sum_amounts(values)


@_tool
def calculate_percentage_tool(part: float, total: float, precision: int = 2) -> str:
    """Format *part / total* as a percentage string.

    Args:
        part (float): Numerator value.
        total (float): Denominator value (must be non-zero).
        precision (int, optional): Number of decimal places. Defaults to ``2``.

    Returns:
        str: Formatted percentage, e.g. "5.38%".
    """
    return calculate_percentage(part, total, precision)


###############################################################################
# 🤖  Build the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure the smolagents ToolCallingAgent.

    Args:
        model_name (str, optional): Chat-model identifier. Defaults to
            "gpt-3.5-turbo-0613".
        api_key (str, optional): OpenAI-compatible API key.
        api_base (str, optional): Alternative base URL for OpenAI-compatible APIs.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance wired to our toolset.
    """

    toolset = [
        list_acquisitions_tool,
        get_acquisition_id_by_target_tool,
        list_asset_line_items_tool,
        get_asset_amount_for_acquisition_tool,
        filter_positive_assets_tool,
        sum_amounts_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,        # reasoning chain is short
        verbosity_level=20,  # keep logs for debugging
        return_full_result=True,
    )


###############################################################################
# 🚀  CLI entry-point – run the agent & capture outputs
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the Humana acquisition QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],  # make JSON-serialisable
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
