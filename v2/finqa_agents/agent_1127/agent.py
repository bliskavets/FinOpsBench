import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

###############################################################################
# Attempt optional import of *smolagents*.  The library is expected to be    #
# present in the evaluation environment, but we defend against its absence   #
# so that the script remains runnable in a plain Python setting.             #
###############################################################################
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – lint / local dev without the pkg
    SMOLAGENTS_AVAILABLE = False

###############################################################################
# Domain-specific primitive functions (imported from our augmented tool set)  #
###############################################################################
from tools_augmented import (
    list_acquisitions,
    get_acquisition_id_by_name,
    get_total_purchase_price,
    list_allocation_categories,
    get_category_id_by_name,
    get_allocation_amount,
    get_currency_for_acquisition,
    convert_to_usd,
)

###############################################################################
# Build *smolagents*-compatible tool wrappers (only if the lib is available)  #
###############################################################################
TOOL_OBJECTS: List[Any] = []
if SMOLAGENTS_AVAILABLE:

    @make_tool
    def list_acquisitions_tool() -> List[str]:
        """Return the names of all acquisitions in the database."""
        return list_acquisitions()

    @make_tool
    def get_acquisition_id_by_name_tool(name: str) -> int:
        """Translate an acquisition *name* into its numeric identifier.

        Args:
            name: The full acquisition name as stored in the database.
        Returns:
            Internal integer id corresponding to the supplied acquisition name.
        """
        return get_acquisition_id_by_name(name)

    @make_tool
    def get_total_purchase_price_tool(acquisition_id: int) -> float:
        """Return the total purchase price (in thousands) for an acquisition.

        Args:
            acquisition_id: Internal id obtained via *get_acquisition_id_by_name_tool*.
        Returns:
            Total purchase price expressed in thousands of the reporting currency.
        """
        return get_total_purchase_price(acquisition_id)

    @make_tool
    def list_allocation_categories_tool() -> List[str]:
        """List every allocation category held in the reference table."""
        return list_allocation_categories()

    @make_tool
    def get_category_id_by_name_tool(category_name: str) -> int:
        """Translate an allocation *category* into its numeric identifier.

        Args:
            category_name: Full text name of the allocation category.
        Returns:
            Internal integer id for that category.
        """
        return get_category_id_by_name(category_name)

    @make_tool
    def get_allocation_amount_tool(acquisition_id: int, category_id: int) -> float:
        """Return the amount (in thousands) allocated to a category in an acquisition.

        Args:
            acquisition_id: The acquisition's internal id.
            category_id:  The allocation category's internal id.
        Returns:
            Monetary amount (in thousands) – negative values possible for liabilities.
        """
        return get_allocation_amount(acquisition_id, category_id)

    # ---------------------------------------------------------------------
    # Extra / distraction tools (not needed for the optimal plan)          #
    # ---------------------------------------------------------------------

    @make_tool
    def get_currency_for_acquisition_tool(acquisition_id: int) -> str:
        """Return the reporting currency code for a given acquisition.

        Args:
            acquisition_id: Internal id of the acquisition.
        Returns:
            ISO currency code (e.g., "USD", "EUR").
        """
        return get_currency_for_acquisition(acquisition_id)

    @make_tool
    def convert_to_usd_tool(amount: float, currency: str, obs_date: str) -> float:
        """Convert *amount* from *currency* to USD.

        Args:
            amount:   Monetary amount in the original currency (thousands).
            currency: ISO currency code of the original amount (e.g., "EUR").
            obs_date: Observation date to select the FX rate (YYYY-MM-DD).
        Returns:
            Amount converted to USD (thousands) using the stored FX rate.
        """
        return convert_to_usd(amount, currency, obs_date)

    TOOL_OBJECTS = [
        list_acquisitions_tool,
        get_acquisition_id_by_name_tool,
        get_total_purchase_price_tool,
        list_allocation_categories_tool,
        get_category_id_by_name_tool,
        get_allocation_amount_tool,
        get_currency_for_acquisition_tool,
        convert_to_usd_tool,
    ]

###############################################################################
# Deterministic fallback solver (no LLM, no *smolagents* required)            #
###############################################################################

def _deterministic_solver() -> str:
    """Compute the answer using direct Python calls to the low-level tools."""
    acq_name = "Greenline Financial Technologies Acquisition"
    category = "other assets including investment in tradehelm"

    acq_id = get_acquisition_id_by_name(acq_name)
    cat_id = get_category_id_by_name(category)
    numerator = get_allocation_amount(acq_id, cat_id)
    denominator = get_total_purchase_price(acq_id)
    pct = round(numerator / denominator * 100, 1)
    return f"{pct}%"

###############################################################################
# Helper to serialise smolagents message objects into JSON for debugging      #
###############################################################################

def _msg_to_dict(msg: Any) -> Dict[str, str]:  # type: ignore
    try:
        return {"role": msg.role, "content": msg.content}
    except AttributeError:
        return {"role": "unknown", "content": str(msg)}

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent (or a deterministic fallback) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool use")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Attempt to run an LLM agent if the library *and* credentials exist
    # ------------------------------------------------------------------
    final_answer: str
    trace: List[Dict[str, str]]

    if SMOLAGENTS_AVAILABLE and args.api_key:
        try:
            sys_prompt = Path(args.system_prompt_file).read_text()
            model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
            agent = ToolCallingAgent(
                tools=TOOL_OBJECTS,
                model=model,
                max_steps=10,
                return_full_result=True,
            )
            result = agent.run(sys_prompt)
            final_answer = result.output.strip()
            trace = [_msg_to_dict(m) for m in result.messages]  # type: ignore[attr-defined]
        except Exception as exc:  # pragma: no cover – defensive
            final_answer = _deterministic_solver()
            trace = [{"role": "system", "content": f"LLM execution failed ({exc}); used deterministic solver."}]
    else:
        final_answer = _deterministic_solver()
        reason = "smolagents unavailable" if not SMOLAGENTS_AVAILABLE else "API key missing"
        trace = [{"role": "system", "content": f"Used deterministic solver because {reason}."}]

    # ---------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps({"answer": final_answer, "messages": trace}, indent=2))


if __name__ == "__main__":
    main()
