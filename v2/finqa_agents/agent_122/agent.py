import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation env will provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_dividend_data,
    get_quarterly_dividend_rates,
    get_quarterly_dividend_payments,
    get_dividend_rate,
    get_dividend_payment,
    list_corporate_actions,
)

###############################################################################
# Tool wrappers exposed to the LLM
###############################################################################


@tool
def list_years_with_dividend_data_tool() -> List[int]:
    """Return a sorted list of fiscal years for which any dividend data exist.

    Returns
    -------
    List[int]
        Distinct years that contain at least one dividend record.
    """
    return list_years_with_dividend_data()


@tool
def get_quarterly_dividend_rates_tool(year: int) -> List[Dict[str, float]]:
    """Retrieve the per-share dividend (USD) declared for every quarter.

    Args:
        year (int): Fiscal year of interest (e.g., ``2014``).

    Returns
    -------
    List[dict]
        Each dictionary contains the keys ``quarter`` (1-4) and
        ``amount_per_share`` (USD).
    """
    return get_quarterly_dividend_rates(year)


@tool
def get_quarterly_dividend_payments_tool(year: int) -> List[Dict[str, float]]:
    """Retrieve the *total cash* dividend paid (USD millions) for each quarter.

    Args:
        year (int): Fiscal year for which dividend payments are requested.

    Returns
    -------
    List[dict]
        Each dictionary provides ``quarter`` (1-4) and
        ``total_amount_millions`` (USD millions).
    """
    return get_quarterly_dividend_payments(year)


@tool
def get_dividend_rate_tool(year: int, quarter: int) -> Optional[float]:
    """Return the per-share dividend (USD) for a specific quarter.

    Args:
        year (int): Fiscal year (e.g., ``2014``).
        quarter (int): Quarter number (1-4).

    Returns
    -------
    float | None
        Dividend per share in USD, or ``None`` if the record is missing.
    """
    return get_dividend_rate(year, quarter)


@tool
def get_dividend_payment_tool(year: int, quarter: int) -> Optional[float]:
    """Return the *total cash* dividend paid (USD millions) in a quarter.

    Args:
        year (int): Fiscal year.
        quarter (int): Quarter number (1-4).

    Returns
    -------
    float | None
        Cash amount in USD millions, or ``None`` if unavailable.
    """
    return get_dividend_payment(year, quarter)


@tool
def list_corporate_actions_tool(year: Optional[int] = None) -> List[Dict[str, str]]:
    """List corporate actions (e.g., merger announcements, repurchases).

    Args:
        year (int, optional): When provided, filters actions to that fiscal
            year.  If omitted, actions from *all* years are returned.

    Returns
    -------
    List[dict]
        Each dictionary contains ``date``, ``type`` and ``notes`` keys.  These
        data are *not* required to compute the current question but supply
        additional context.
    """
    return list_corporate_actions(year)

###############################################################################
# Helper – assemble the agent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to our tools."""

    tools = [
        list_years_with_dividend_data_tool,
        get_quarterly_dividend_rates_tool,
        get_quarterly_dividend_payments_tool,
        get_dividend_rate_tool,
        get_dividend_payment_tool,
        list_corporate_actions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # increase if debugging
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the dividend-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (if any)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer = agent_result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
