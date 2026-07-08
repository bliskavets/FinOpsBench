import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple, Any

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation image expected to have smolagents
    raise ImportError(
        "The `smolagents` package is required to run this file. Install it with\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_obligation_categories,
    get_obligation_amount,
    get_total_obligations_for_year,
    get_total_pe_commitment,
    get_funded_pe_commitment,
    get_pe_commitment_schedule,
)

###############################################################################
#                       smolagents-compatible tool wrappers                  #
###############################################################################
# NOTE: We wrap each low-level Python function with `@make_tool` so that the  #
# tool is visible to the LLM during the reasoning process.                    #
###############################################################################


@make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all company names in the DB.

    Returns:
        List[str]: Company names sorted A→Z.
    """
    return list_companies()


@make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a human-readable company name to its numeric ``company_id``.

    Args:
        company_name (str): Exact (case-insensitive) company name.

    Returns:
        Optional[int]: Internal identifier, or ``None`` if not found.
    """
    return get_company_id(company_name)


@make_tool
def list_obligation_categories_tool(company_name: str, year: int) -> List[str]:
    """List contractual-obligation categories that a company reports for a year.

    Args:
        company_name (str): e.g. "Acme Corp".
        year (int): Fiscal year (e.g. 2019).

    Returns:
        List[str]: Obligation category labels.
    """
    return list_obligation_categories(company_name, year)


@make_tool
def get_obligation_amount_tool(company_name: str, category: str, year: int) -> Optional[int]:
    """Return the amount (in millions) for a single ``(company, category, year)``.

    Args:
        company_name (str): Company name.
        category (str): Obligation category.
        year (int): Fiscal year.

    Returns:
        Optional[int]: Amount in millions, or ``None`` if the record is absent.
    """
    return get_obligation_amount(company_name, category, year)


@make_tool
def get_total_obligations_for_year_tool(company_name: str, year: int) -> Optional[int]:
    """Return the *sum* of all contractual-obligation categories for a company/year.

    Args:
        company_name (str): Company name.
        year (int): Fiscal year.

    Returns:
        Optional[int]: Total obligations in millions.
    """
    return get_total_obligations_for_year(company_name, year)


@make_tool
def get_total_pe_commitment_tool(company_name: str) -> Optional[int]:
    """Return the authorised total private-equity commitment.

    Args:
        company_name (str): Company name.

    Returns:
        Optional[int]: Commitment in millions.
    """
    return get_total_pe_commitment(company_name)


@make_tool
def get_funded_pe_commitment_tool(company_name: str) -> Optional[int]:
    """Return how much of the PE commitment has already been funded.

    Args:
        company_name (str): Company name.

    Returns:
        Optional[int]: Funded amount in millions.
    """
    return get_funded_pe_commitment(company_name)


@make_tool
def get_pe_commitment_schedule_tool(company_name: str) -> List[Tuple[int, int]]:
    """Return management’s projected cash-call schedule for the PE programme.

    Args:
        company_name (str): Company name.

    Returns:
        List[Tuple[int,int]]: ``(planned_year, planned_amount)`` pairs.
    """
    return get_pe_commitment_schedule(company_name)


###############################################################################
#                     Helper – construct the ToolCallingAgent               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create the smolagents ``ToolCallingAgent`` wired to all domain tools."""

    tools = [
        list_companies_tool,
        get_company_id_tool,
        list_obligation_categories_tool,
        get_obligation_amount_tool,
        get_total_obligations_for_year_tool,
        get_total_pe_commitment_tool,
        get_funded_pe_commitment_tool,
        get_pe_commitment_schedule_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,
        verbosity_level=20,      # high verbosity for easier debugging
        return_full_result=True, # we need full trace for the verbose log
    )


###############################################################################
#                                CLI entry-point                            #
###############################################################################

def main() -> None:  # noqa: D401 – imperative voice is fine here
    """Run the LLM agent and persist both the answer and the reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Provider API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the API provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # `result.output` can be *any* JSON-serialisable type (str, int, …).
    # Convert to string representation to guarantee downstream compatibility.
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Prepare verbose payload (tolerate models/messages without `model_dump`)
    verbose_payload: dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
