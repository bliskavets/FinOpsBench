import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra will install it
    raise ImportError(
        "The 'smolagents' package is required. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_period_id_by_exact_name,
    get_monthly_period_ids_for_quarter,
    get_shares_purchased_by_period_id,
    sum_shares_for_period_ids,
    calculate_percentage,
    # Decoy helpers ---------------------------------------------------------
    get_average_price_for_period,
    list_all_quarterly_period_names,
)

# =============================================================================
# 1.  Wrap every helper with a smolagents "tool" façade
# =============================================================================

@_make_tool
def find_period_id_by_exact_name_tool(period_name: str) -> int:
    """Return the internal identifier of a reporting period.

    Args:
        period_name (str): Exact textual name of the period, e.g. "october 2010" or
            "total fourth quarter 2010".

    Returns:
        int: Primary-key ``id`` corresponding to that period.
    """
    return find_period_id_by_exact_name(period_name)


@_make_tool
def get_monthly_period_ids_for_quarter_tool(year: int, quarter_label: str) -> List[int]:
    """Return the three *monthly* period-ids that make up a quarter.

    Args:
        year (int): Fiscal year (e.g. 2010).
        quarter_label (str): One of "first", "second", "third", "fourth".

    Returns:
        List[int]: Period-ids in chronological order (October, November, December
        for the "fourth" quarter, etc.).
    """
    return get_monthly_period_ids_for_quarter(year, quarter_label)


@_make_tool
def get_shares_purchased_by_period_id_tool(period_id: int) -> int:
    """Fetch the *shares_purchased* metric for a specific period.

    Args:
        period_id (int): Internal identifier obtained from one of the other tools.

    Returns:
        int: Number of shares repurchased during that period.
    """
    return get_shares_purchased_by_period_id(period_id)


@_make_tool
def sum_shares_for_period_ids_tool(period_ids: List[int]) -> int:
    """Aggregate the *shares_purchased* numbers for several periods.

    Args:
        period_ids (List[int]): A list of period identifiers.

    Returns:
        int: Combined share-repurchase total for the supplied periods.
    """
    return sum_shares_for_period_ids(period_ids)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Compute ``part / whole`` as a percentage string.

    Args:
        part (int): Numerator of the fraction.
        whole (int): Denominator of the fraction (must be non-zero).
        decimals (int, optional): Number of decimal places to include. Defaults to 1.

    Returns:
        str: Formatted percentage such as "49.5%".
    """
    return calculate_percentage(part, whole, decimals)

# ---------------------------------------------------------------------------
# Optional / distracting helpers – make the search space larger for the agent
# ---------------------------------------------------------------------------

@_make_tool
def get_average_price_for_period_tool(period_name: str) -> float:
    """Return the average price paid per share during a given period (decoy).

    Args:
        period_name (str): Exact textual name of the period.

    Returns:
        float: Average price paid per share in USD.
    """
    return get_average_price_for_period(period_name)


@_make_tool
def list_all_quarterly_period_names_tool(year: int) -> List[str]:
    """List the names of all quarterly periods for *year* (decoy helper).

    Args:
        year (int): Fiscal year (e.g. 2010).

    Returns:
        List[str]: Human-readable names of quarterly reporting periods.
    """
    return list_all_quarterly_period_names(year)

# =============================================================================
# 2.  Helper to assemble a ToolCallingAgent wired with the above tools
# =============================================================================

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): LLM provider API key.
        api_base (Optional[str]): Custom API base URL if required.

    Returns:
        ToolCallingAgent: Configured agent capable of invoking our tools.
    """

    tool_objects = [
        find_period_id_by_exact_name_tool,
        get_monthly_period_ids_for_quarter_tool,
        get_shares_purchased_by_period_id_tool,
        sum_shares_for_period_ids_tool,
        calculate_percentage_tool,
        # decoys -----------------------------------------------------------
        get_average_price_for_period_tool,
        list_all_quarterly_period_names_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,   # include intermediate reasoning in verbose trace
        return_full_result=True,
    )
    return agent

# =============================================================================
# 3.  Command-line interface
# =============================================================================

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file storing reasoning & tool-call trace")

    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & execute agent ---------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    verbose_payload = {
        "output": result.output,
        "messages": [m.to_json() if hasattr(m, "to_json") else str(m) for m in result.messages],
    }

    # 3️⃣  Persist -------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()