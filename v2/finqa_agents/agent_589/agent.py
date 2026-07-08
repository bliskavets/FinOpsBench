import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party  –  smolagents                                                       
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented tool-kit)                                
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id,
    list_all_categories,
    get_rollforward_amount_by_id,
    get_ending_unrecognized_tax_benefit,
    get_average_fx_rate,
    get_tax_audit_status,
)

###############################################################################
# Tool wrappers – each function is decorated so *smolagents* can discover it.  
###############################################################################


@_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal numeric id that corresponds to a roll-forward
    *category* (e.g. "settlements", "balance_at_dec_31").

    Args:
        category_name: Exact textual name of the category whose id is needed.

    Returns:
        Integer primary-key id of the requested category.
    """
    return get_category_id(category_name)


@_tool
def list_all_categories_tool() -> List[Dict[str, Any]]:
    """List every roll-forward category available in the database.

    Returns:
        A list of dictionaries, each containing ``id``, ``name`` and
        ``description`` keys describing a category.
    """
    return list_all_categories()


@_tool
def get_rollforward_amount_by_id_tool(year: int, category_id: int) -> float:
    """Fetch the amount booked for a specific *year* and *category* id.

    Args:
        year: Fiscal year of interest (e.g. 2015).
        category_id: Primary-key id retrieved via ``get_category_id_tool``.

    Returns:
        The amount (in millions) recorded for that (year, category) pair.
    """
    return get_rollforward_amount_by_id(year, category_id)


@_tool
def get_ending_unrecognized_tax_benefit_tool(year: int) -> float:
    """Return the *ending* balance of unrecognised tax benefits for ``year``.

    Args:
        year: Fiscal year whose Dec-31 balance is required.

    Returns:
        Ending balance (in millions) of unrecognised tax benefits.
    """
    return get_ending_unrecognized_tax_benefit(year)

# -------------------------------- distractions ------------------------------


@_tool
def get_average_fx_rate_tool(currency: str, year: int) -> float:
    """Return the average USD/FX rate for a currency during ``year``.

    Args:
        currency: ISO currency code (e.g. "EUR").
        year: Calendar year (e.g. 2016).

    Returns:
        Average USD exchange rate for the currency in that year (float).
    """
    return get_average_fx_rate(currency, year)


@_tool
def get_tax_audit_status_tool(jurisdiction: str, tax_year: int) -> str:
    """Return the *tax audit* status for a jurisdiction and tax year.

    Args:
        jurisdiction: Country / jurisdiction name (e.g. "Brazil").
        tax_year: Tax year under examination (integer).

    Returns:
        A short text describing the audit status ("open", "closed", etc.).
    """
    return get_tax_audit_status(jurisdiction, tax_year)

###############################################################################
# Helper – build a ToolCallingAgent                                             
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Identifier of the chat model to use (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (if required).
        api_base: Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for inference.
    """

    tool_registry = [
        get_category_id_tool,
        list_all_categories_tool,
        get_rollforward_amount_by_id_tool,
        get_ending_unrecognized_tax_benefit_tool,
        get_average_fx_rate_tool,      # distraction
        get_tax_audit_status_tool,     # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                              
###############################################################################

def main() -> None:  # noqa: D401 – simple launcher
    """Run the LLM-powered agent and store both terse and verbose outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent (smolagents)")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="Path to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write full reasoning as JSON")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1) Read prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2) Build + run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3) Persist outputs
    final_answer = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    # Verbose artefact – use pydantic's model_dump when available
    try:
        verbose_payload: Any = result.model_dump()
    except AttributeError:
        verbose_payload = {"result_str": str(result)}

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
