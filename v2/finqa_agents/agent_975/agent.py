import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# smolagents imports – available in the evaluation container
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – should not happen in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` before running agent.py"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_share_programs,
    get_program_global_limit,
    get_periods_for_program,
    list_available_periods,
    get_transaction_details,
    list_dividend_declarations,
    get_stock_split_ratio,
)

###############################################################################
# smolagents tool-wrappers – every parameter **must** be documented in the
# docstring so that smolagents can derive a JSON schema automatically.
###############################################################################

@_tool
def list_share_programs_tool() -> List[str]:
    """Return the names of all share-repurchase programmes authorised by the board.

    Returns:
        A list of programme names, for example ::

            ["2018 Share Repurchase Authorisation"]
    """
    return list_share_programs()


@_tool
def get_program_global_limit_tool(program_name: str) -> float:
    """Return the USD notional limit authorised by the board for a programme.

    Args:
        program_name: The *exact* name of the share-repurchase programme as
            returned by ``list_share_programs_tool``.

    Returns:
        The authorised limit in US dollars (float).
    """
    return get_program_global_limit(program_name)


@_tool
def get_periods_for_program_tool(program_name: str) -> List[str]:
    """List all accounting periods that belong to *program_name*.

    Args:
        program_name: The name of the share-repurchase programme obtained via
            ``list_share_programs_tool``.

    Returns:
        A list of period labels (e.g. ["October 2018", "November 2018", ...]).
    """
    return get_periods_for_program(program_name)


@_tool
def list_available_periods_tool() -> List[str]:
    """Return every period label across all share-repurchase programmes.

    Returns:
        A list of strings such as ["October 2018", "November 2018", ...].
    """
    return list_available_periods()


@_tool
def get_transaction_details_tool(period_label: str) -> List[Dict[str, float]]:
    """Return every repurchase transaction executed in *period_label*.

    Args:
        period_label: The accounting period label (e.g., "October 2018").

    Returns:
        A list where each element is a dict with the keys:
            • ``shares`` – number of shares bought (int)
            • ``price_per_share`` – execution price in USD (float)
    """
    return get_transaction_details(period_label)


# ----------------------------- Distraction tools ----------------------------

@_tool
def list_dividend_declarations_tool() -> List[tuple]:
    """Return historical cash-dividend declarations.

    Returns:
        A list of tuples ``(declaration_date, amount_per_share)``.  This tool
        is a decoy for the current task.
    """
    return list_dividend_declarations()


@_tool
def get_stock_split_ratio_tool(split_date: str) -> float:
    """Return the stock-split ratio effective on *split_date*.

    Args:
        split_date: Date string in ISO format (YYYY-MM-DD).

    Returns:
        The split ratio as a float (e.g., 2.0 for a 2-for-1 split).  Provided
        as a distraction – not needed for the main question.
    """
    return get_stock_split_ratio(split_date)

###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to all available tools."""

    tools = [
        list_share_programs_tool,
        get_program_global_limit_tool,
        get_periods_for_program_tool,
        list_available_periods_tool,
        get_transaction_details_tool,
        # distractions
        list_dividend_declarations_tool,
        get_stock_split_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous to avoid premature termination
        verbosity_level=20,    # high verbosity helps debugging
        return_full_result=True,
    )

###############################################################################
# CLI entry-point (spec defined in the task description)
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model identifier"
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the full agent result including reasoning",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent -------------------------------------------------
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "final_output": result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
