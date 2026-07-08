import argparse
import json
import sys
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Import domain-specific helper functions from our augmented tool suite       
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_revenue_sources,
    get_revenue_amount,
    list_investments_by_type,
    get_investment_gain,
    get_investment_name,
    get_all_investment_types,
)

###############################################################################
# smolagents – wrap each helper as an LLM-callable Tool                       #
###############################################################################


@_make_tool
def list_revenue_sources_tool(year: int) -> List[str]:
    """Return all revenue-source labels recorded for **year**.

    Args:
        year: Fiscal year (e.g., ``2017``).

    Returns:
        A list of source labels (strings) found in the *equity_revenue_breakdown*
        table for the given year.
    """
    return list_revenue_sources(year)


@_make_tool
def get_revenue_amount_tool(year: int, source: str) -> float:
    """Return the amount, in **billions USD**, for *(year, source)*.

    Args:
        year: Fiscal year (e.g., ``2017``).
        source: Revenue-source label (e.g., ``"net_revenues_from_equity_securities"``).

    Returns:
        Numeric amount expressed in billions of USD.
    """
    return get_revenue_amount(year, source)


@_make_tool
def list_investments_by_type_tool(investment_type: str) -> List[int]:
    """Return IDs of all investments of a given **investment_type**.

    Args:
        investment_type: Investment category (e.g., ``"private_equity"``).

    Returns:
        A list of ``investment_id`` integers matching the requested type.
    """
    return list_investments_by_type(investment_type)


@_make_tool
def get_investment_gain_tool(investment_id: int, year: int) -> float:
    """Return the gain/loss for a specific investment and year.

    Args:
        investment_id: Identifier of the investment entity.
        year: Fiscal year.

    Returns:
        Gain (positive) or loss (negative) expressed in billions of USD.
    """
    return get_investment_gain(investment_id, year)


@_make_tool
def get_investment_name_tool(investment_id: int) -> str:
    """Return the human-readable *name* for an **investment_id**.

    Args:
        investment_id: Identifier of the investment entity.

    Returns:
        The investment's name.
    """
    return get_investment_name(investment_id)


@_make_tool
def get_all_investment_types_tool() -> List[str]:
    """Return every distinct investment type present in the database.

    Returns:
        A list of investment-type strings (e.g., ``["private_equity", "debt"]``).
    """
    return get_all_investment_types()

###############################################################################
# Helper – build the ToolCallingAgent                                        #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` wired to our tools."""

    tools = [
        list_revenue_sources_tool,
        get_revenue_amount_tool,
        list_investments_by_type_tool,
        get_investment_gain_tool,
        get_investment_name_tool,
        get_all_investment_types_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity for easier debugging
        return_full_result=True,
    )

###############################################################################
# CLI entry point                                                            #
###############################################################################

def _serialize_messages(msgs: List[Any]) -> List[str]:
    """Convert ChatMessage objects (or dicts) to plain strings for JSON dump."""
    return [str(m) for m in msgs]


def main() -> None:  # noqa: D401 – imperative mood
    """Run the agent and persist answer plus verbose trace to disk."""

    parser = argparse.ArgumentParser(description="Run the Goldman-Sachs QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="System-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name")
    parser.add_argument("--api_key", default=None, help="API key for provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for provider")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: dict[str, Any] = {
        "answer": final_answer,
        "messages": _serialize_messages(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(
            "Usage: python agent.py --system_prompt_file PROMPT --output ANSWER.txt "
            "--output_verbose TRACE.json [--model_name MODEL] [--api_key KEY] [--api_base URL]",
            file=sys.stderr,
        )
        sys.exit(1)

    main()