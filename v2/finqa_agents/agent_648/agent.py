import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Any

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_investments_by_target,
    get_stake_percentage_by_investment,
    get_investment_amount,
    convert_to_usd,
    calculate_total_enterprise_value,
    list_companies_invested_by,
    get_average_stake_percentage_for_investor,
)

TARGET_COMPANY = "UTI Asset Management Company and affiliate"

###############################################################################
# 1️⃣  Deterministic (model-free) fallback logic
###############################################################################

def _compute_answer_offline() -> str:
    """Derive the answer using direct function calls – no LLM required.

    Returns:
        The implied TEV **as a string rounded to two decimals**.
    """
    inv_ids: List[int] = list_investments_by_target(TARGET_COMPANY)
    if not inv_ids:
        raise RuntimeError("Target company not found in synthetic DB.")

    for inv_id in inv_ids:
        stake = get_stake_percentage_by_investment(inv_id)
        amt_tuple: Optional[Tuple[float, str]] = get_investment_amount(inv_id)
        if stake is None or amt_tuple is None:
            continue  # incomplete record – try next one
        amount_raw, currency = amt_tuple
        amount_usd = convert_to_usd(amount_raw, currency)
        if amount_usd is None:
            continue  # unknown FX – skip
        tev = calculate_total_enterprise_value(amount_usd, stake)
        return f"{tev:.2f}"

    raise RuntimeError("Incomplete data – could not derive enterprise value.")

###############################################################################
# 2️⃣  Optional smolagents integration
###############################################################################

_AGENT_TOOLS: List[Any] = []  # populated lazily only if an LLM run is requested


def _initialise_smolagents_tools() -> None:
    """Create wrappers around our helper functions and register them as tools.

    The *smolagents* library converts Python functions to JSON-schema aware
    tools by inspecting type hints **and** the docstring.  Therefore we must
    supply proper *Args* and *Returns* sections in each docstring so that the
    JSON schema generation does not fail (this was the root cause of the crash
    we are fixing now).
    """
    global _AGENT_TOOLS  # noqa: PLW0603 – we mutate the module-level list

    from smolagents.tools import tool as _tool  # local import to avoid hard dep

    # ---------------------------------------------------------------------
    # Main tools truly needed to reach the answer
    # ---------------------------------------------------------------------

    @_tool
    def list_investments_by_target_tool(target_company_name: str) -> List[int]:
        """Return all *investment IDs* where the supplied company was the target.

        Args:
            target_company_name: Exact name of the target company.

        Returns:
            A list of integer *investment_id* values (can be empty).
        """
        return list_investments_by_target(target_company_name)

    @_tool
    def get_stake_percentage_by_investment_tool(investment_id: int) -> Optional[float]:
        """Return the equity stake percentage for a given investment.

        Args:
            investment_id: The unique identifier of the investment record.

        Returns:
            Stake percentage (e.g., *26.0*) or *None* if not found.
        """
        return get_stake_percentage_by_investment(investment_id)

    @_tool
    def get_investment_amount_tool(investment_id: int) -> Optional[Tuple[float, str]]:
        """Return the amount paid and its currency for a given investment.

        Args:
            investment_id: The unique identifier of the investment record.

        Returns:
            A tuple ``(amount, currency_code)`` where *amount* is a float and
            *currency_code* is an ISO string (e.g., "USD").  Returns *None* if
            the record is missing.
        """
        return get_investment_amount(investment_id)

    @_tool
    def convert_to_usd_tool(amount: float, currency_code: str) -> Optional[float]:
        """Convert a monetary amount into USD using stored FX rates.

        Args:
            amount: Numeric amount denominated in *currency_code*.
            currency_code: ISO currency code corresponding to *amount*.

        Returns:
            The USD equivalent as a float, or *None* if the currency is
            unknown to the database.
        """
        return convert_to_usd(amount, currency_code)

    @_tool
    def calculate_total_enterprise_value_tool(price_million_usd: float, stake_percent: float) -> float:
        """Compute the implied total enterprise value (TEV).

        Args:
            price_million_usd: Purchase price expressed in *millions of USD*.
            stake_percent: Percentage stake that the price corresponds to.

        Returns:
            Implied TEV in millions of USD.
        """
        return calculate_total_enterprise_value(price_million_usd, stake_percent)

    # ---------------------------------------------------------------------
    # Two extra *distractor* tools – not required for optimal reasoning
    # ---------------------------------------------------------------------

    @_tool
    def list_companies_invested_by_tool(investor_company_name: str) -> List[str]:
        """List all target companies that a given investor has backed.

        Args:
            investor_company_name: Exact name of the investor company.

        Returns:
            Alphabetically sorted list of company names.
        """
        return list_companies_invested_by(investor_company_name)

    @_tool
    def get_average_stake_percentage_for_investor_tool(investor_company_name: str) -> Optional[float]:
        """Return the investor's *average* equity stake across deals.

        Args:
            investor_company_name: Exact name of the investor company.

        Returns:
            Average stake percentage or *None* if the investor has no deals.
        """
        return get_average_stake_percentage_for_investor(investor_company_name)

    # Register all wrappers so the agent can access them
    _AGENT_TOOLS = [
        list_investments_by_target_tool,
        get_stake_percentage_by_investment_tool,
        get_investment_amount_tool,
        convert_to_usd_tool,
        calculate_total_enterprise_value_tool,
        list_companies_invested_by_tool,                 # distractor
        get_average_stake_percentage_for_investor_tool,  # distractor
    ]


def _run_smolagents(system_prompt: str, model_name: str, api_key: Optional[str], api_base: Optional[str]) -> str:
    """Invoke a *smolagents* LLM agent to answer the question using the tools."""

    try:
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
    except ImportError as exc:  # pragma: no cover – evaluation env should have it
        raise RuntimeError("smolagents package not available – cannot run LLM agent") from exc

    if not _AGENT_TOOLS:
        _initialise_smolagents_tools()

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=_AGENT_TOOLS, model=model, max_steps=12, verbosity_level=0)

    result = agent.run(system_prompt)
    # In recent *smolagents* versions `.run` returns an object with `.output`
    return (result.output if hasattr(result, "output") else str(result)).strip()

###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Synthetic finance QA agent runner")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="offline", help="LLM model name – use 'offline' for deterministic mode")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    if args.model_name.lower() == "offline":
        final_answer = _compute_answer_offline()
        reasoning_blob = {"reasoning": "offline deterministic path"}
    else:
        final_answer = _run_smolagents(system_prompt, args.model_name, args.api_key, args.api_base)
        reasoning_blob = {"reasoning": "tool-calling agent path"}

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(reasoning_blob))


if __name__ == "__main__":
    main()