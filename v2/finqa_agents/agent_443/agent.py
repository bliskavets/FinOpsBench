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
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – ensured in the eval image
    raise ImportError(
        "The 'smolagents' package must be available in the runtime environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolkit)      
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id,
    list_all_settlement_codes,
    get_settlement_basic_info,
    find_settlements_between_companies,
    get_element_amount_million,
    compute_total_amount_million,
    calculate_percentage,
    get_full_monetary_breakdown,
)

###############################################################################
#  Tool wrappers – each **must** have a complete docstring so that            #
#  smolagents can generate a JSON schema automatically.                       #
###############################################################################

@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return the names of every company stored in the database.

    Args:
        None
    Returns:
        A list of company names sorted alphabetically.
    """
    return list_all_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Map a *company name* to its internal numeric identifier.

    Args:
        company_name: Exact name of the company (case insensitive).
    Returns:
        The primary-key integer id for the company, or **None** if the name is
        not found in the database.
    """
    return get_company_id(company_name)


@_make_tool
def list_all_settlement_codes_tool() -> List[str]:
    """Return the short *codes* that uniquely identify each settlement.

    Args:
        None
    Returns:
        A list of settlement codes (strings) sorted alphabetically.
    """
    return list_all_settlement_codes()


@_make_tool
def get_settlement_basic_info_tool(code: str) -> Optional[Dict[str, Any]]:
    """Fetch basic metadata for a settlement.

    Args:
        code: The short settlement code returned by
              `list_all_settlement_codes_tool`.
    Returns:
        A dictionary with keys:
            • id  – internal numeric identifier (int)
            • description – textual description (str)
            • date – ISO date string (YYYY-MM-DD)
        Returns **None** if the code does not exist.
    """
    return get_settlement_basic_info(code)


@_make_tool
def find_settlements_between_companies_tool(company1: str, company2: str) -> List[str]:
    """Find settlements that involve *both* specified companies.

    Args:
        company1: Name of the first company (e.g. "Edwards Lifesciences").
        company2: Name of the second company (e.g. "Medtronic").
    Returns:
        A list of settlement codes where the two companies appear as parties
        in the related lawsuit(s).  The list may be empty if no such
        settlement exists in the database.
    """
    return find_settlements_between_companies(company1, company2)


@_make_tool
def get_element_amount_million_tool(settlement_id: int, element_type_name: str) -> float:
    """Return the monetary amount (in **millions of USD**) for a settlement element.

    Args:
        settlement_id: Internal numeric identifier of the settlement.
        element_type_name: Name of the element type (e.g. "license agreement").
    Returns:
        The amount expressed in millions of U.S. dollars.
    """
    return get_element_amount_million(settlement_id, element_type_name)


@_make_tool
def compute_total_amount_million_tool(settlement_id: int) -> float:
    """Compute the *total* monetary amount (in millions) for the settlement.

    Args:
        settlement_id: Internal numeric id of the settlement.
    Returns:
        Sum of all monetary elements assigned to the settlement (USD millions).
    """
    return compute_total_amount_million(settlement_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 0) -> str:
    """Utility – express *part / whole* as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value – must be non-zero.
        decimals: Number of decimal places to include (default **0** for an
                  integer percentage).
    Returns:
        A string such as "22%" or "22.5%" depending on *decimals*.
    """
    return calculate_percentage(part, whole, decimals)


@_make_tool
def get_full_monetary_breakdown_tool(settlement_id: int) -> Dict[str, float]:
    """Return the complete monetary breakdown for a settlement.

    Args:
        settlement_id: Internal numeric identifier for the settlement.
    Returns:
        A mapping where *keys* are element names (str) and *values* are the
        corresponding amounts in millions of USD (float).
    """
    return get_full_monetary_breakdown(settlement_id)


###############################################################################
#  Agent factory                                                              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance-litigation tools.

    Args:
        model_name: Chat model identifier (defaults to OpenAI's 0613 flavour).
        api_key: API key for the model provider, if required.
        api_base: Alternate base URL for an OpenAI-compatible deployment.
    Returns:
        A *smolagents* ToolCallingAgent ready to run with the given model.
    """

    tool_objects = [
        list_all_companies_tool,
        get_company_id_tool,
        list_all_settlement_codes_tool,
        get_settlement_basic_info_tool,
        find_settlements_between_companies_tool,
        get_element_amount_million_tool,
        compute_total_amount_million_tool,
        calculate_percentage_tool,
        get_full_monetary_breakdown_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,       # generous step budget
        verbosity_level=20, # capture reasoning for debugging
        return_full_result=True,
    )

###############################################################################
#  CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI
    """Execute the LLM agent and persist both the final answer & verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent (smolagents).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI compatible base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "agent_messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
