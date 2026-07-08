import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "This script requires the `smolagents` package. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_yearly_repurchase_total,
    get_monthly_repurchase_shares,
    get_quarter_months,
    get_quarterly_repurchase_total,
    get_quarterly_eps,
    list_repurchase_programs,
    get_employee_stock_grants_for_month,
)

###############################################################################
# Helper: wrap raw callables with smolagents' @_tool decorator
###############################################################################

@_tool
def get_yearly_repurchase_total_tool(year: int) -> int:
    """Return total shares repurchased in a given calendar *year*.

    Args:
        year: Four-digit calendar year (e.g., ``2014``).

    Returns:
        Total number of shares repurchased in the specified year.
    """
    return get_yearly_repurchase_total(year)


@_tool
def get_monthly_repurchase_shares_tool(year: int, month: int) -> int:
    """Return shares repurchased in a specific *month* of a *year*.

    Args:
        year: Four-digit calendar year (e.g., ``2014``).
        month: Calendar month number where 1 = Jan … 12 = Dec.

    Returns:
        Number of shares repurchased during that month.
    """
    return get_monthly_repurchase_shares(year, month)


@_tool
def get_quarter_months_tool(quarter: int) -> List[int]:
    """Return the list of month numbers that compose a fiscal *quarter*.

    Args:
        quarter: Fiscal quarter (1, 2, 3, or 4).

    Returns:
        A list with the three month numbers belonging to that quarter.
        Example: ``4 → [10, 11, 12]``.
    """
    return get_quarter_months(quarter)


@_tool
def get_quarterly_repurchase_total_tool(year: int, quarter: int) -> int:
    """Return total shares repurchased within a fiscal *quarter*.

    Args:
        year: Four-digit calendar year (e.g., ``2014``).
        quarter: Fiscal quarter (1–4).

    Returns:
        Shares repurchased in the specified quarter.
    """
    return get_quarterly_repurchase_total(year, quarter)

###############################################################################
# Distraction / non-essential tools – included for realism
###############################################################################

@_tool
def get_quarterly_eps_tool(year: int, quarter: int) -> float:
    """Return earnings-per-share for a fiscal quarter (noise helper).

    Args:
        year: Fiscal year.
        quarter: Fiscal quarter (1–4).

    Returns:
        Reported earnings-per-share value.
    """
    return get_quarterly_eps(year, quarter)


@_tool
def list_repurchase_programs_tool() -> List[Dict[str, Any]]:
    """List all board-authorised share-repurchase programmes (noise)."""
    return list_repurchase_programs()


@_tool
def get_employee_stock_grants_for_month_tool(year: int, month: int) -> int:
    """Return shares granted to employees in a month (irrelevant noise).

    Args:
        year: Calendar year.
        month: Calendar month (1–12).

    Returns:
        Total shares granted to employees in that month.
    """
    return get_employee_stock_grants_for_month(year, month)


ALL_TOOLS: List[Tool] = [
    get_yearly_repurchase_total_tool,
    get_monthly_repurchase_shares_tool,
    get_quarter_months_tool,
    get_quarterly_repurchase_total_tool,
    # noisy extras
    get_quarterly_eps_tool,
    list_repurchase_programs_tool,
    get_employee_stock_grants_for_month_tool,
]


# ---------------------------------------------------------------------------
# Factory: build the ToolCallingAgent object
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a smolagents ``ToolCallingAgent``.

    Args:
        model_name: OpenAI chat-model ID (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:  OpenAI API key (can be ``None`` if set via env-var).
        api_base: Optional custom OpenAI-compatible base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance wired to our tools.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the share-repurchase analytics agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File for the agent’s final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if env-var is set)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    # Plain answer (string) → output file
    Path(args.output).write_text(result.output.strip())

    # Verbose JSON (safe: convert to serialisable dict)
    verbose_payload = {
        "answer": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
