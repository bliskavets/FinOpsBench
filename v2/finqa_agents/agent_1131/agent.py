import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluator expected to have it
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_investment_type_id,
    get_investment_amount,
    calculate_ratio,
    list_companies,
    list_investment_types,
    get_company_yearly_totals,
)

# ---------------------------------------------------------------------------
# Tool wrappers – every function MUST have a fully-qualified Google-style
# docstring so that *smolagents* can derive the JSON schema.
# ---------------------------------------------------------------------------

@_tool
def get_company_id_tool(company_name: str) -> int:  # type: ignore[valid-type]
    """Return the internal identifier for a company.

    Args:
        company_name (str): Official company name – e.g. "ETBH".

    Returns:
        int: Primary-key identifier used in the database.
    """
    return get_company_id(company_name)


@_tool
def get_investment_type_id_tool(type_name: str) -> int:  # type: ignore[valid-type]
    """Return the internal identifier for an investment type.

    Args:
        type_name (str): Investment type – e.g. "FHLB stock".

    Returns:
        int: Primary-key identifier for the investment type.
    """
    return get_investment_type_id(type_name)


@_tool
def get_investment_amount_tool(company_id: int, type_id: int, year: int) -> float:  # type: ignore[valid-type]
    """Fetch the amount (in millions USD) for a given company × type × year.

    Args:
        company_id (int): Identifier retrieved via ``get_company_id_tool``.
        type_id (int): Identifier retrieved via ``get_investment_type_id_tool``.
        year (int): Calendar year (e.g. 2013).

    Returns:
        float: Amount expressed in millions of U.S. dollars.
    """
    return get_investment_amount(company_id, type_id, year)


@_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:  # type: ignore[valid-type]
    """Divide *numerator* by *denominator* (no rounding applied).

    Args:
        numerator (float): The dividend in the calculation.
        denominator (float): The divisor in the calculation.

    Returns:
        float: ``numerator / denominator``.
    """
    return calculate_ratio(numerator, denominator)


# ---------------------------- Supplementary tools --------------------------

@_tool
def list_companies_tool() -> List[str]:  # type: ignore[valid-type]
    """List all companies available in the dataset.

    Returns:
        List[str]: Alphabetically sorted company names.
    """
    return list_companies()


@_tool
def list_investment_types_tool() -> List[str]:  # type: ignore[valid-type]
    """List every investment type present in the dataset.

    Returns:
        List[str]: Investment type names.
    """
    return list_investment_types()


@_tool
def get_company_yearly_totals_tool(company_name: str, year: int) -> float:  # type: ignore[valid-type]
    """Return the sum of **all** investments for a company in a year.

    Args:
        company_name (str): Company name – e.g. "ETBH".
        year (int): Calendar year – e.g. 2013.

    Returns:
        float: Aggregate amount in millions of USD.
    """
    return get_company_yearly_totals(company_name, year)


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to the above tools."""

    tools = [
        get_company_id_tool,
        get_investment_type_id_tool,
        get_investment_amount_tool,
        calculate_ratio_tool,
        list_companies_tool,
        list_investment_types_tool,
        get_company_yearly_totals_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=llm, max_steps=12, return_full_result=True)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    """Run the tool-calling agent and persist both short & verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final answer* (plain text)")
    parser.add_argument("--output_verbose", required=True, help="Path to write verbose JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for the LLM")
    parser.add_argument("--api_key", default=None, help="Optional API key for the provider")
    parser.add_argument("--api_base", default=None, help="Optional alternative base URL for the provider")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
