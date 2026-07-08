import argparse
import json
from pathlib import Path
from typing import Optional, List

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-specific functions imported from our *augmented* tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_rsu_record_id,
    list_metric_names,
    get_metric_value,
    get_units_thousands_by_record,
    get_fair_value_by_record,
    multiply,
    get_peer_total_return,
    average_peer_return,
)

###############################################################################
#  Wrap low-level functions into smol-agents Tool objects with **complete**
#  docstrings so JSON schema generation succeeds.
###############################################################################

@_make_tool
def find_rsu_record_id_tool(row_label: str, as_of_date: Optional[str] = None) -> Optional[int]:
    """Return the internal identifier of an RSU disclosure record.

    Args:
        row_label (str): The textual row label, for example ``"nonvested"`` or
            ``"granted"``.
        as_of_date (Optional[str]): The ISO-8601 date (e.g. ``"2009-12-31"``)
            that qualifies the record.  Pass ``None`` for rows without a date
            (e.g. the generic *granted* line).

    Returns:
        Optional[int]: The primary-key ID of the matching record, or ``None`` if
        no match exists.
    """
    return find_rsu_record_id(row_label, as_of_date)


@_make_tool
def list_metric_names_tool(record_id: int) -> List[str]:
    """List all metric names available for a given RSU record.

    Args:
        record_id (int): The primary-key identifier obtained from
            :pyfunc:`find_rsu_record_id_tool`.

    Returns:
        List[str]: A list of metric names such as ``["units_thousands",
        "fair_value"]``.
    """
    return list_metric_names(record_id)


@_make_tool
def get_metric_value_tool(record_id: int, metric_name: str) -> Optional[float]:
    """Retrieve a numeric metric for an RSU record.

    Args:
        record_id (int): Identifier of the RSU record.
        metric_name (str): Name of the metric to fetch (e.g.
            ``"units_thousands"`` or ``"fair_value"``).

    Returns:
        Optional[float]: The requested metric value, or ``None`` if the metric
        does not exist for the record.
    """
    return get_metric_value(record_id, metric_name)


@_make_tool
def get_units_thousands_by_record_tool(record_id: int) -> Optional[float]:
    """Return the *units_thousands* metric for the specified RSU record.

    Args:
        record_id (int): Identifier of the RSU record.

    Returns:
        Optional[float]: Number of RSU units expressed in *thousands*, or
        ``None`` if unavailable.
    """
    return get_units_thousands_by_record(record_id)


@_make_tool
def get_fair_value_by_record_tool(record_id: int) -> Optional[float]:
    """Return the *fair_value* (USD per unit) metric for the RSU record.

    Args:
        record_id (int): Identifier of the RSU record.

    Returns:
        Optional[float]: Weighted-average fair value per unit, or ``None`` if
        unavailable.
    """
    return get_fair_value_by_record(record_id)


@_make_tool
def multiply_tool(a: float, b: float) -> float:
    """Return the product of two numbers.

    Args:
        a (float): First operand.
        b (float): Second operand.

    Returns:
        float: The result ``a × b``.
    """
    return multiply(a, b)


# ------------------------------  Decoy Tools  ------------------------------

@_make_tool
def get_peer_total_return_tool(peer_symbol: str, report_date: str) -> Optional[float]:
    """Fetch total shareholder return for a peer-group company (decoy).

    Args:
        peer_symbol (str): Ticker symbol of the peer company.
        report_date (str): ISO date string for which to retrieve the return.

    Returns:
        Optional[float]: Total return percentage, or ``None`` if not found.
    """
    return get_peer_total_return(peer_symbol, report_date)


@_make_tool
def average_peer_return_tool(report_date: str) -> Optional[float]:
    """Compute the average peer-group return on a given date (decoy).

    Args:
        report_date (str): ISO date (e.g. ``"2009-12-31"``).

    Returns:
        Optional[float]: Average return value, or ``None`` if no data exists.
    """
    return average_peer_return(report_date)


###############################################################################
#  Helper to construct the agent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all defined tools.

    Args:
        model_name (str): Chat model identifier (default ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the provider.
        api_base (Optional[str]): Base URL for the provider (if different from
            the default).

    Returns:
        ToolCallingAgent: Configured smol-agents agent ready for execution.
    """

    tool_objs = [
        find_rsu_record_id_tool,
        list_metric_names_tool,
        get_metric_value_tool,
        get_units_thousands_by_record_tool,
        get_fair_value_by_record_tool,
        multiply_tool,
        # Decoy helpers
        get_peer_total_return_tool,
        average_peer_return_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
#  Command-line entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent on the supplied system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Run the RSU valuation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
