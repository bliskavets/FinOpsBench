import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation env will have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_years_for_company,
    list_cash_component_names,
    get_component_amount,
    get_credit_facility_amount,
    get_negative_cash_components,
)

###############################################################################
# Tool wrappers – exposed to the LLM via the @_tool decorator
###############################################################################


@_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all company names present in the database."""

    return list_companies()


@_tool
def list_years_for_company_tool(company_name: str) -> List[int]:
    """List fiscal years that contain cash-component data for a company.

    Args:
        company_name: The legal name of the company whose fiscal years you want to
            list (e.g. "BlackRock").

    Returns:
        A list of fiscal years (ascending order).
    """

    return list_years_for_company(company_name)


@_tool
def list_cash_component_names_tool(company_name: str, year: int) -> List[str]:
    """List every cash component recorded for *company_name* in *year*.

    Args:
        company_name: Company for which to list the cash components.
        year: Fiscal year of interest (e.g. 2017).

    Returns:
        A list of component names.
    """

    return list_cash_component_names(company_name, year)


@_tool
def get_component_amount_tool(company_name: str, year: int, component_name: str) -> int:
    """Fetch the numeric amount (in millions of USD) for a specific cash component.

    Args:
        company_name: Company whose component amount you wish to retrieve.
        year: Fiscal year (e.g. 2017).
        component_name: Exact name of the component as stored in the DB (e.g.
            "cash and cash equivalents ( 1 )").

    Returns:
        The component amount expressed in millions of dollars.
    """

    return get_component_amount(company_name, year, component_name)


# ---------------------------------------------------------------------------
# Supplementary / distractor tools – not required for the optimal answer path
# ---------------------------------------------------------------------------


@_tool
def get_credit_facility_amount_tool(company_name: str, year: int) -> Optional[int]:
    """Return the undrawn credit-facility amount for *company_name* in *year*.

    Args:
        company_name: Company whose undrawn credit facility you want.
        year: Fiscal year of interest.

    Returns:
        Amount in millions, or ``None`` if the company/year lacks such a component.
    """

    return get_credit_facility_amount(company_name, year)


@_tool
def get_negative_cash_components_tool(company_name: str, year: int) -> Dict[str, int]:
    """Retrieve cash components with negative values for *company_name* in *year*.

    Args:
        company_name: The company of interest.
        year: Fiscal year (e.g. 2016).

    Returns:
        Mapping of component names → negative amounts (in millions of USD).
    """

    return get_negative_cash_components(company_name, year)

###############################################################################
# Agent constructor
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a *smolagents* ``ToolCallingAgent`` instance.

    Args:
        model_name: The chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key: Provider API key (if required).
        api_base: Custom API base URL (optional).

    Returns:
        A fully-configured agent ready for inference.
    """

    tools = [
        list_companies_tool,
        list_years_for_company_tool,
        list_cash_component_names_tool,
        get_component_amount_tool,
        get_credit_facility_amount_tool,
        get_negative_cash_components_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# Command-line interface
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM-powered financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any).")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer_str: str = str(agent_result.output).strip()
    Path(args.output).write_text(final_answer_str)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer_str,
        "messages": str(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
