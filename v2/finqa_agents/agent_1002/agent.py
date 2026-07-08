import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Import the *real* low-level helper functions from our augmented tool module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisition_dates as _list_acquisition_dates,
    get_acquisition_id as _get_acquisition_id,
    list_financial_metrics as _list_financial_metrics,
    get_financial_metric as _get_financial_metric,
    list_segment_names as _list_segment_names,
    get_acquisition_ids_by_segment as _get_acquisition_ids_by_segment,
    get_distracting_metric as _get_distracting_metric,
)

###############################################################################
#                      🎯  WRAP DB HELPERS AS TOOLS                           #
###############################################################################
# NOTE:  smolagents parses docstrings to build JSON schemas for arguments.    #
#        Therefore every parameter **must** be documented under an "Args:"   #
#        section (Google-style or Numpy-style).                               #
###############################################################################

@make_tool
def list_acquisition_dates() -> List[str]:
    """Return all acquisition dates stored in the database.

    Returns:
        A list of ISO-8601 date strings (YYYY-MM-DD) sorted in ascending order.
    """
    return _list_acquisition_dates()


@make_tool
def get_acquisition_id(acquisition_date: str) -> Optional[int]:
    """Translate an acquisition date into its internal *acquisition_id*.

    Args:
        acquisition_date: The acquisition date in ISO-8601 format (YYYY-MM-DD).

    Returns:
        The integer *acquisition_id* if the date exists in the DB, otherwise
        ``None``.
    """
    return _get_acquisition_id(acquisition_date)


@make_tool
def list_financial_metrics(acquisition_id: int) -> List[str]:
    """List all financial metric names recorded for a given acquisition.

    Args:
        acquisition_id: The internal identifier of an acquisition.

    Returns:
        A list of metric names (e.g., ``"purchase_price"``,
        ``"net_tangible_assets"``).
    """
    return _list_financial_metrics(acquisition_id)


@make_tool
def get_financial_metric(acquisition_id: int, metric: str) -> Optional[float]:
    """Fetch a numerical financial metric for an acquisition.

    Args:
        acquisition_id: The internal identifier of an acquisition.
        metric: The metric name to retrieve (e.g., ``"purchase_price"``).

    Returns:
        The metric value expressed in *millions* of USD, or ``None`` if the
        metric is absent.
    """
    return _get_financial_metric(acquisition_id, metric)


# --------------------------- Auxiliary / noise tools ---------------------------

@make_tool
def list_segment_names() -> List[str]:
    """Return all business-segment names present in the database.

    Returns:
        A list of distinct segment names such as ``"Commercial"`` or
        ``"Government"``.  These are **not** essential for the main task but
        provide extra navigation capabilities.
    """
    return _list_segment_names()


@make_tool
def get_acquisition_ids_by_segment(segment_name: str) -> List[int]:
    """Return all acquisition IDs associated with a business segment.

    Args:
        segment_name: A business-segment label obtained via
            ``list_segment_names``.

    Returns:
        A list of integer *acquisition_id* values that belong to the specified
        segment (possibly empty).
    """
    return _get_acquisition_ids_by_segment(segment_name)


@make_tool
def get_distracting_metric(acquisition_id: int, metric: str) -> Optional[float]:
    """Return a *non-essential* metric (e.g., goodwill) for an acquisition.

    Args:
        acquisition_id: The internal identifier of an acquisition.
        metric: Metric name stored in the ``distracting_metrics`` table.

    Returns:
        The metric value or ``None`` if the metric is not available.
    """
    return _get_distracting_metric(acquisition_id, metric)

###############################################################################
#                         🚀  BUILD & RUN THE AGENT                           #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to the tool set defined above.

    Args:
        model_name: Name of the chat model to use (e.g., ``"gpt-3.5-turbo"``).
        api_key: Optional API key (passed through to the model backend).
        api_base: Optional alternative base URL for API requests.

    Returns:
        An initialised ``ToolCallingAgent`` ready for inference.
    """
    tool_set = [
        list_acquisition_dates,
        get_acquisition_id,
        list_financial_metrics,
        get_financial_metric,
        list_segment_names,              # noise
        get_acquisition_ids_by_segment,  # noise
        get_distracting_metric,          # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_set,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                CLI DRIVER                                   #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="Path to the final answer file")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to the JSON file capturing the agent's full output (reasoning, tool calls)",
    )
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip() if hasattr(result, "output") else str(result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise verbose data for later inspection (fall back to str() if needed)
    try:
        verbose_json = json.dumps(result, default=str, indent=2)
    except TypeError:
        verbose_json = json.dumps({"output": final_answer, "raw": str(result)})

    Path(args.output_verbose).write_text(verbose_json)


if __name__ == "__main__":
    main()
