import argparse
import json
from pathlib import Path
from typing import List, Optional

# -----------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# -----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # noqa: F401
    from smolagents.tools import tool as make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# -----------------------------------------------------------------------------
# Domain-specific helpers (augmented tool-set) – **import only what exists**
# -----------------------------------------------------------------------------
from tools_augmented import (
    get_fiscal_year_id,
    get_award_category_id,
    get_action_id,
    get_award_shares_thousands,
    fetch_non_vested_shares,
    calculate_percentage_change,
    format_as_percentage,
    list_award_categories,
    get_share_price_on,
)

###############################################################################
#                             Tool wrappers                                   #
###############################################################################

@make_tool
def get_fiscal_year_id_tool(year_number: int) -> int:
    """Return the internal DB identifier for the provided fiscal year.

    Args:
        year_number: Four-digit fiscal year (e.g., ``2013``).

    Returns:
        Surrogate key (integer) for the *fiscal_years* table.
    """
    return get_fiscal_year_id(year_number)


@make_tool
def get_award_category_id_tool(name: str) -> int:
    """Return the internal DB identifier for a given award category name.

    Args:
        name: Exact text of the award category (e.g.,
              ``"non-vested performance awards"``).

    Returns:
        Surrogate key (integer) for the *award_categories* table.
    """
    return get_award_category_id(name)


@make_tool
def get_action_id_tool(code: str) -> int:
    """Return the internal DB identifier for an award-action code.

    Args:
        code: Action code such as ``"beginning_of_year"`` or ``"end_of_year"``.

    Returns:
        Surrogate key (integer) for the *award_actions* table.
    """
    return get_action_id(code)


@make_tool
def get_award_shares_thousands_tool(
    fiscal_year_id: int, category_id: int, action_id: int
) -> float:
    """Return the *shares_thousands* metric for the specified IDs.

    Args:
        fiscal_year_id: Surrogate key from *fiscal_years*.
        category_id:    Surrogate key from *award_categories*.
        action_id:      Surrogate key from *award_actions*.

    Returns:
        Number of shares (in **thousands**).
    """
    return get_award_shares_thousands(fiscal_year_id, category_id, action_id)


@make_tool
def fetch_non_vested_shares_tool(year: int, when: str) -> float:
    """Convenience helper that fetches non-vested balances.

    Args:
        year: Fiscal year (e.g., 2013).
        when: Either ``"beginning"`` or ``"end"``.

    Returns:
        Shares outstanding (in thousands) for the requested point in time.
    """
    return fetch_non_vested_shares(year, when)


@make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the signed percent change.

    Args:
        old_value: Starting figure.
        new_value: Ending figure.

    Returns:
        Percentage change expressed as a float (e.g., ``-25.0``).
    """
    return calculate_percentage_change(old_value, new_value)


@make_tool
def format_as_percentage_tool(pct: float, round_to: int = 0) -> str:
    """Format a numeric percentage into a human-readable string.

    Args:
        pct:       Raw percentage value (positive or negative).
        round_to:  Number of decimals to keep (default: 0 => integer).

    Returns:
        Formatted percentage string, e.g., ``"-25%"`` or ``"+3%"``.
    """
    return format_as_percentage(pct, round_to)

# --------------------------- Optional / distractors -------------------------
@make_tool
def list_award_categories_tool() -> List[str]:
    """List all award categories present in the database (mostly a distraction).

    Returns:
        A list of award-category names.
    """
    return list_award_categories()


@make_tool
def get_share_price_on_tool(date_iso: str) -> float:
    """Return the company share price on a given calendar date.

    Args:
        date_iso: Date in ISO-8601 format (``YYYY-MM-DD``).

    Returns:
        Share price (float, USD).
    """
    return get_share_price_on(date_iso)

###############################################################################
#                        Agent factory function                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to all defined tools."""

    tools = [
        get_fiscal_year_id_tool,
        get_award_category_id_tool,
        get_action_id_tool,
        get_award_shares_thousands_tool,
        fetch_non_vested_shares_tool,
        calculate_percentage_change_tool,
        format_as_percentage_tool,
        # distractors
        list_award_categories_tool,
        get_share_price_on_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )

###############################################################################
#                              CLI wrapper                                    #
###############################################################################

def main() -> None:
    """Command-line entry-point to execute the agent."""

    parser = argparse.ArgumentParser(description="Run the Snap-on financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with agent reasoning trail")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")

    verbose_payload = {
        "answer": answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
