import argparse
import json
from pathlib import Path
from typing import Any, List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as e:  # pragma: no cover – library expected in eval env
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific logic  (augmented packaging toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    list_regions_for_segment_year,
    get_segment_region_sales_raw,
    convert_to_usd,
    compute_percentage,
    get_segment_total_sales_native,   # optional – distraction
    list_all_regions,                 # optional – distraction
)

###############################################################################
#                                Tool wrappers                                #
###############################################################################
# Each wrapper MUST include proper type hints so that *smolagents* can build   #
# the JSON schema automatically.                                               #
###############################################################################

@make_tool
def list_business_segments_tool() -> List[str]:
    """Return the list of business-segment names present in the database.

    Returns:
        List[str]: e.g. ["Consumer Packaging", "Pulp", ...]
    """
    return list_business_segments()


@make_tool
def list_regions_for_segment_year_tool(segment: str, year: int) -> List[str]:
    """List all regions that have sales for *segment* in *year*.

    Args:
        segment (str): Business segment name.
        year (int): Fiscal year.

    Returns:
        List[str]: Region names.
    """
    return list_regions_for_segment_year(segment, year)


@make_tool
def get_segment_region_sales_raw_tool(segment: str, region: str, year: int) -> Tuple[float, str]:
    """Get a raw sales amount and its original currency.

    Args:
        segment (str): Segment name.
        region (str): Region name.
        year (int): Fiscal year.

    Returns:
        Tuple[float, str]: (amount_in_millions, currency_code)
    """
    return get_segment_region_sales_raw(segment, region, year)


@make_tool
def convert_to_usd_tool(amount_million: float, currency: str, year: int) -> float:
    """Convert *amount_million* from *currency* to USD for the given year.

    Args:
        amount_million (float): Amount in millions of the original currency.
        currency (str): ISO currency code.
        year (int): Fiscal year.

    Returns:
        float: Amount in millions of USD.
    """
    return convert_to_usd(amount_million, currency, year)


@make_tool
def compute_percentage_tool(part: float, whole: float) -> int:
    """Compute percentage of *part* over *whole* (rounded).

    Args:
        part (float): Numerator.
        whole (float): Denominator (must be non-zero).

    Returns:
        int: Percentage value e.g. 59.
    """
    return compute_percentage(part, whole)

# ─────────────────────────── Optional / distraction tools ────────────────────

@make_tool
def get_segment_total_sales_native_tool(segment: str, year: int) -> List[Tuple[str, float]]:
    """Return aggregated sales for *segment*/*year* grouped by native currency.

    Args:
        segment (str): Segment name.
        year (int): Fiscal year.

    Returns:
        List[Tuple[str, float]]: Each tuple is (currency_code, amount_millions).
    """
    return get_segment_total_sales_native(segment, year)


@make_tool
def list_all_regions_tool() -> List[str]:
    """Return every geographic region contained in the database.

    Returns:
        List[str]: Region names.
    """
    return list_all_regions()

###############################################################################
#                                Agent builder                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct the ToolCallingAgent wired to our financial tools."""

    toolset = [
        list_business_segments_tool,
        list_regions_for_segment_year_tool,
        get_segment_region_sales_raw_tool,
        convert_to_usd_tool,
        compute_percentage_tool,
        # distractions
        get_segment_total_sales_native_tool,
        list_all_regions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,          # reasonable safety-net
        verbosity_level=20,    # keep reasoning traces
        return_full_result=True,
    )

###############################################################################
#                               JSON utilities                                #
###############################################################################

def _jsonify(obj: Any):
    """Best-effort conversion of complex objects to JSON-serialisable types."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [_jsonify(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _jsonify(v) for k, v in obj.items()}
    # fall back to string representation
    return str(obj)

###############################################################################
#                                    CLI                                      #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the given system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning & tool traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="Provider API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract final answer & message trace depending on return type
    if isinstance(result, str):
        final_answer = result.strip()
        messages = []
    else:
        final_answer = str(getattr(result, "output", str(result))).strip()
        messages = getattr(result, "messages", [])

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {"output": final_answer, "messages": _jsonify(messages)}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
