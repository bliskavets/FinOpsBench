import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Import *business-logic* helpers built in the previous steps (augmented set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_discontinued_segments,
    get_available_years_for_segment,
    list_metric_codes,
    get_metric_nice_name,
    get_metric_value,
    get_net_sales,
    get_income_from_operations,
)

###############################################################################
# 1️⃣  Wrap each callable into a smolagents Tool object
###############################################################################

@make_tool
def list_discontinued_segments_tool() -> List[str]:
    """Return the names of business segments whose status is recorded as
    discontinued.

    Returns:
        List[str]: A list of segment names, e.g. ["Glass (Discontinued)", ...].
    """
    return list_discontinued_segments()


@make_tool
def get_available_years_for_segment_tool(segment_name: str) -> List[int]:
    """Return the list of fiscal years for which *any* metric exists for a
    given segment.

    Args:
        segment_name (str): The exact name of the segment as returned by
            `list_discontinued_segments_tool` (for example
            "Glass (Discontinued)").

    Returns:
        List[int]: Sorted list of fiscal years, e.g. [2014, 2015, 2016].
    """
    return get_available_years_for_segment(segment_name)


@make_tool
def list_metric_codes_tool() -> List[str]:
    """Return **all** metric codes present in the database.

    Returns:
        List[str]: A list such as ["NET_SALES", "INCOME_FROM_OPERATIONS", ...].
    """
    return list_metric_codes()


@make_tool
def get_metric_nice_name_tool(metric_code: str) -> Optional[str]:
    """Translate an internal metric code to its human-friendly label.

    Args:
        metric_code (str): For example "INCOME_FROM_OPERATIONS".

    Returns:
        Optional[str]: The human-readable label (e.g. "Income From Operations")
        or ``None`` if the code is unknown.
    """
    return get_metric_nice_name(metric_code)


@make_tool
def get_metric_value_tool(segment_name: str, metric_code: str, year: int) -> Optional[float]:
    """Fetch the numeric value stored for *(segment, metric, year)*.

    Args:
        segment_name (str): Business segment name.
        metric_code  (str): Metric code such as "NET_SALES".
        year         (int): Fiscal year (e.g. 2016).

    Returns:
        Optional[float]: The value (commonly in millions USD) or ``None`` if
        missing.
    """
    return get_metric_value(segment_name, metric_code, year)


@make_tool
def get_net_sales_tool(segment_name: str, year: int) -> Optional[float]:
    """Convenience wrapper returning **Net Sales** for a segment/year.

    Args:
        segment_name (str): Business segment name.
        year         (int): Fiscal year.

    Returns:
        Optional[float]: Net-sales figure (millions USD) or ``None``.
    """
    return get_net_sales(segment_name, year)


@make_tool
def get_income_from_operations_tool(segment_name: str, year: int) -> Optional[float]:
    """Convenience wrapper returning **Income From Operations** for a segment/year.

    Args:
        segment_name (str): Business segment name.
        year         (int): Fiscal year.

    Returns:
        Optional[float]: Income-from-operations figure (millions USD) or
        ``None``.
    """
    return get_income_from_operations(segment_name, year)


###############################################################################
# 2️⃣  Helper – assemble an agent wired to the toolbox
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): OpenAI-compatible chat model (default: gpt-3.5-turbo-0613).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Alternative base URL for non-OpenAI endpoints.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools = [
        list_discontinued_segments_tool,
        get_available_years_for_segment_tool,
        list_metric_codes_tool,
        get_metric_nice_name_tool,
        get_metric_value_tool,
        get_net_sales_tool,
        get_income_from_operations_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,      # emit detailed trace for debugging
        return_full_result=True, # we want the message & tool history
    )


###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the PPG financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key (can come from env var)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent ------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ------------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    # Serialise messages as strings to avoid non-JSON-serialisable objects
    verbose_payload = {
        "final_answer": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()