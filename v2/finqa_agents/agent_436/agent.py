import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – the smolagents package
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plan_categories,
    get_plan_id_by_category,
    list_available_years,
    fetch_shares,
    fetch_weighted_price,
    compute_plan_dollar_value,
    convert_to_millions,
    get_most_recent_year,
)

###############################################################################
# Each helper is wrapped with the @tool decorator so the LLM can call it.      #
# The docstrings MUST provide argument descriptions – this is required by      #
# smolagents to build a JSON schema of the function signature.                 #
###############################################################################

@_make_tool
def list_plan_categories_tool(approved_only: bool = False) -> List[str]:
    """Return the text names of all equity-compensation plan categories.

    Args:
        approved_only (bool): When *True* include only plans whose
            ``approved_status`` equals ``'approved'``.

    Returns:
        List[str]: A list of plan category strings.
    """
    return list_plan_categories(approved_only)


@_make_tool
def get_plan_id_by_category_tool(category: str) -> Optional[int]:
    """Map a plan *category* string to its internal numeric ``plan_id``.

    Args:
        category (str): The exact textual name of the plan category
            (case-insensitive).

    Returns:
        Optional[int]: The corresponding ``plan_id`` or ``None`` if the
        category is not found.
    """
    return get_plan_id_by_category(category)


@_make_tool
def list_available_years_tool(plan_id: int) -> List[int]:
    """List disclosure years for a given ``plan_id``.

    Args:
        plan_id (int): The internal identifier obtained from
            ``get_plan_id_by_category``.

    Returns:
        List[int]: Sorted fiscal years for which disclosure metrics are
        stored.
    """
    return list_available_years(plan_id)


@_make_tool
def fetch_shares_tool(plan_id: int, year: int) -> Optional[int]:
    """Retrieve the *number of shares* (column a) for ``plan_id`` / ``year``.

    Args:
        plan_id (int): Identifier of the plan.
        year (int): Disclosure fiscal year (e.g., 2014).

    Returns:
        Optional[int]: Number of shares, or ``None`` when not available.
    """
    return fetch_shares(plan_id, year)


@_make_tool
def fetch_weighted_price_tool(plan_id: int, year: int) -> Optional[float]:
    """Retrieve the weighted-average *exercise price* (column b).

    Args:
        plan_id (int): Identifier of the plan.
        year (int): Disclosure fiscal year (e.g., 2014).

    Returns:
        Optional[float]: Weighted-average exercise price, or ``None`` if
        missing.
    """
    return fetch_weighted_price(plan_id, year)


@_make_tool
def compute_plan_dollar_value_tool(shares: int, weighted_price: float) -> float:
    """Compute total dollar value by multiplying *shares* × *weighted_price*.

    Args:
        shares (int): Number of shares.
        weighted_price (float): Weighted-average exercise price per share.

    Returns:
        float: Total dollar amount (not converted to millions).
    """
    return compute_plan_dollar_value(shares, weighted_price)


@_make_tool
def convert_to_millions_tool(amount_dollars: float, decimals: int = 1) -> float:
    """Convert a dollar amount to *millions* of USD.

    Args:
        amount_dollars (float): Absolute dollar amount.
        decimals (int): Number of decimal places to round to (default 1).

    Returns:
        float: Amount expressed in millions of dollars, rounded.
    """
    return convert_to_millions(amount_dollars, decimals)


@_make_tool
def get_most_recent_year_tool(plan_id: int) -> Optional[int]:
    """Return the latest disclosure year recorded for ``plan_id``.

    Args:
        plan_id (int): The plan identifier.

    Returns:
        Optional[int]: Maximum year value, or ``None`` if no metrics exist.
    """
    return get_most_recent_year(plan_id)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent wired with the above tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Chat-model ID understood by smolagents' ``OpenAIModel``.
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Alternative base URL (for Azure etc.).

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tool_objects = [
        list_plan_categories_tool,
        get_plan_id_by_category_tool,
        list_available_years_tool,
        fetch_shares_tool,
        fetch_weighted_price_tool,
        compute_plan_dollar_value_tool,
        convert_to_millions_tool,
        get_most_recent_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,           # ample allowance; optimal path ≈ 5–6 calls
        verbosity_level=20,     # include reasoning & tool-invocation in logs
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point required by evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Execute the LLM agent and persist both short and verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the equity-plan valuation agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Load the system prompt ********************************************************
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent **********************************************************
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs ***************************************************************
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": agent_result.messages,  # serialisable via default=str below
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()