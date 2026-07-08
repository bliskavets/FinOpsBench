import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ──────────────────────────────────────────────────────────────────────────────
# External dependency – smolagents
# ──────────────────────────────────────────────────────────────────────────────
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it via `pip install smolagents`."
    ) from exc

# ──────────────────────────────────────────────────────────────────────────────
# Domain-specific primitive helpers (augmented toolset)
# ──────────────────────────────────────────────────────────────────────────────
from tools_augmented import (
    fetch_plan_id,
    list_regions_by_us_flag,
    get_expense_local,
    get_fx_rate,
    convert_to_usd,
    calculate_percentage_change,
    dump_expenses_for_year,  # deliberate red-herring
)

###############################################################################
# 1️⃣  Wrap every low-level helper exposed by tools_augmented.py as a
#     *smolagents* Tool.  Each wrapper MUST have a fully-fledged docstring that
#     documents every argument, otherwise smolagents will refuse to build the
#     JSON schema that underpins tool calling.
###############################################################################

@_make_tool
def fetch_plan_id_tool(plan_name: str) -> int:
    """Return the numeric *plan_id* corresponding to a plan name.

    Args:
        plan_name: Human-readable name of the retirement-plan category
            (e.g., "defined benefit" or "defined contribution").

    Returns:
        The integer identifier (primary key) representing this plan category in
        the synthetic database.
    """
    return fetch_plan_id(plan_name)


@_make_tool
def list_regions_by_us_flag_tool(is_us: bool) -> List[int]:
    """List region identifiers filtered by US vs non-US.

    Args:
        is_us: If True, return the *US* regions only; if False, return the
            *non-US* regions.

    Returns:
        A sorted list of integer ``region_id`` values that satisfy the filter.
    """
    return list_regions_by_us_flag(is_us)


@_make_tool
def get_expense_local_tool(plan_id: int, region_id: int, fiscal_year: int) -> Dict[str, Any]:
    """Fetch a single expense record in local currency.

    Args:
        plan_id: Numeric identifier of the retirement-plan category.
        region_id: Numeric identifier of the geographic region.
        fiscal_year: Fiscal year for which the expense is requested (e.g., 2010).

    Returns:
        A dictionary with keys ``amount_local`` (float, expressed in *millions*
        of the local currency) and ``currency_code`` (ISO currency code).
    """
    amount_local, currency_code = get_expense_local(plan_id, region_id, fiscal_year)
    return {"amount_local": amount_local, "currency_code": currency_code}


@_make_tool
def get_fx_rate_tool(fiscal_year: int, currency_code: str) -> float:
    """Return the USD-per-unit FX rate for a currency in a given year.

    Args:
        fiscal_year: Fiscal year of interest (e.g., 2010).
        currency_code: Three-letter ISO currency code (e.g., "EUR", "JPY").

    Returns:
        The exchange rate expressed as *USD per 1 unit* of the currency for the
        specified fiscal year.
    """
    return get_fx_rate(fiscal_year, currency_code)


@_make_tool
def convert_to_usd_tool(amount_local: float, usd_per_unit: float) -> float:
    """Convert a local-currency amount to USD.

    Args:
        amount_local: Amount in *millions* of the local currency.
        usd_per_unit: FX rate (USD received for 1 unit of the currency).

    Returns:
        The equivalent amount in *millions* of USD, rounded to 4 decimal places.
    """
    return convert_to_usd(amount_local, usd_per_unit)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change between two values.

    Args:
        new_value: The more recent value (numerator).
        old_value: The earlier value (denominator).

    Returns:
        Percentage change computed as ``((new − old) / old) * 100`` rounded to
        one decimal place.
    """
    return calculate_percentage_change(new_value, old_value)


@_make_tool
def dump_expenses_for_year_tool(fiscal_year: int) -> List[Dict[str, Any]]:
    """Return **all** raw expense rows for a fiscal year (mostly noise).

    Args:
        fiscal_year: Fiscal year for which all expense rows should be returned.

    Returns:
        A list of dictionaries.  Each dict contains the raw columns from the
        ``expenses`` table (plan_id, region_id, amount_local, currency_code).
    """
    return dump_expenses_for_year(fiscal_year)

###############################################################################
# 2️⃣  Helper that builds the ToolCallingAgent wired to the wrapped tools.
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent with our finance-specific tools.

    Args:
        model_name: Identifier of the chat model to use (e.g., "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (OpenAI-compatible).
        api_base: Optional non-default API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready to run.
    """

    tool_objs: List[Tool] = [
        fetch_plan_id_tool,
        list_regions_by_us_flag_tool,
        get_expense_local_tool,
        get_fx_rate_tool,
        convert_to_usd_tool,
        calculate_percentage_change_tool,
        dump_expenses_for_year_tool,  # red-herring – still exposed
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,          # more than enough for the optimal chain
        verbosity_level=20,    # ensure tool calls are captured in JSON trace
        return_full_result=True,
    )
    return agent

###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent on the given system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the retirement-plan QA agent (tool-enabled).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's FINAL answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist the plain answer and the verbose trace
    Path(args.output).write_text(final_answer)

    trace_dict = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_dict, indent=2))


if __name__ == "__main__":
    main()
