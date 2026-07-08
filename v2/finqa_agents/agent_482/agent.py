import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – ensured in evaluation image
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – import after smolagents
    search_items as _search_items,
    get_item_id as _get_item_id,
    get_yearly_balance as _get_yearly_balance,
    compute_percentage_change as _compute_pct_change,
    get_quarterly_balance as _get_quarterly_balance,  # distractor
    list_fx_rates as _list_fx_rates,                  # distractor
    get_yearly_balance_by_name as _get_yearly_balance_by_name,
)

###############################################################################
# 1.  TOOL WRAPPERS (decorated so the LLM can invoke them)                    #
###############################################################################


@_make_tool
def search_items_tool(keyword: str) -> List[str]:
    """Search for item names that contain the *keyword*.

    Args:
        keyword: Case-insensitive substring to look for within item names.

    Returns:
        A list of matching item names sorted alphabetically.
    """
    return _search_items(keyword)


@_make_tool
def get_item_id_tool(item_name: str) -> int:
    """Translate a human-readable *item_name* into its internal identifier.

    Args:
        item_name: Exact name of the line-item (case-insensitive).

    Returns:
        Integer primary-key `item_id` corresponding to *item_name*.
    """
    return _get_item_id(item_name)


@_make_tool
def get_yearly_balance_tool(item_id: int, year: int) -> float:
    """Fetch an item's balance for a specific fiscal year.

    Args:
        item_id: Internal identifier obtained from ``get_item_id_tool``.
        year: Fiscal year (e.g., 2014).

    Returns:
        Amount in millions of USD recorded for the given *item_id* and *year*.
    """
    return _get_yearly_balance(item_id, year)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer period's numeric value.
        old_value: The older period's numeric value (baseline).
        decimals: Number of decimal places to include in the formatted output.

    Returns:
        A formatted percentage string such as ``"3.3%"``.
    """
    return _compute_pct_change(new_value, old_value, decimals)


# ---------------------------------------------------------------------------
#  Distractor / supplementary tools (NOT required for the optimal solution)  
# ---------------------------------------------------------------------------


@_make_tool
def get_quarterly_balance_tool(item_id: int, year: int, quarter: int) -> float:
    """Return an item's quarterly balance (noise – usually unnecessary).

    Args:
        item_id: Internal identifier of the item.
        year: Fiscal year (e.g., 2014).
        quarter: Quarter number (1-4).

    Returns:
        Quarterly balance in millions of USD for the specified parameters.
    """
    return _get_quarterly_balance(item_id, year, quarter)


@_make_tool
def list_fx_rates_tool(year: int) -> List[Tuple[str, float]]:
    """List FX rates to USD for a given *year* (pure distraction).

    Args:
        year: Calendar year of interest (e.g., 2014).

    Returns:
        A list of tuples ``(currency_code, rate_to_usd)``.
    """
    return _list_fx_rates(year)


@_make_tool
def get_yearly_balance_by_name_tool(item_name: str, year: int) -> float:
    """Convenience wrapper: directly fetch yearly balance using *item_name*.

    Args:
        item_name: Exact line-item name.
        year: Fiscal year desired.

    Returns:
        Balance in millions of USD for the specified item and year.
    """
    return _get_yearly_balance_by_name(item_name, year)


###############################################################################
# 2.  AGENT FACTORY                                                           #
###############################################################################


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 12,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to all defined tools.

    Args:
        model_name: Chat-model identifier passed to ``OpenAIModel``.
        api_key: Optional API key for the provider.
        api_base: Optional custom endpoint for the provider.
        max_steps: Upper bound on tool-calling turns the agent may take.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    toolset: List[Tool] = [
        search_items_tool,
        get_item_id_tool,
        get_yearly_balance_tool,
        compute_percentage_change_tool,
        # distractors below --------------------------------------------------
        get_quarterly_balance_tool,
        list_fx_rates_tool,
        # convenience alias ---------------------------------------------------
        get_yearly_balance_by_name_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=max_steps,
        verbosity_level=20,  # keep verbose for debugging / evaluation
        return_full_result=True,
    )


###############################################################################
# 3.  CLI entry-point                                                         #
###############################################################################


def main() -> None:  # noqa: D401 simple CLI
    """Execute the agent on the supplied system prompt and save results."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="Provider API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(agent_result.output.strip())

    # 4️⃣  Persist verbose reasoning trace (JSON-serialisable)
    verbose_payload = {
        "output": agent_result.output,
        "messages": [vars(m) if not isinstance(m, dict) else m for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
