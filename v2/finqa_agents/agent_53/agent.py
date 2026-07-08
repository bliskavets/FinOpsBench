import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents import Tool, ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Import domain-specific helpers from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_by_name,
    list_bond_issues_for_company,
    get_issue_total_amount,
    list_tranches_for_issue,
    list_all_companies,
    list_issues_due_in_year,
)

###############################################################################
# 🛠️  Thin wrappers around the raw helper functions.
#      Each wrapper has a *complete* Google-style docstring so that
#      smolagents can derive an accurate JSON schema for tool calling.
###############################################################################

@make_tool
def find_company_by_name_tool(partial_name: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Search for companies whose legal name contains *partial_name*.

    Args:
        partial_name (str): Case-insensitive substring to search for in the
            ``companies.name`` column.

    Returns:
        List[Dict[str, Any]]: A list where each element is a mapping with the
        keys ``company_id`` (int) and ``name`` (str) for every matching
        company.
    """
    return find_company_by_name(partial_name)


@make_tool
def list_bond_issues_for_company_tool(company_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """List every bond issue (series) that *company_id* has outstanding.

    Args:
        company_id (int): Primary key of the row in the ``companies`` table
            that identifies the desired company.

    Returns:
        List[Dict[str, Any]]: A list where each element contains the keys
        ``issue_id`` (int), ``series_name`` (str), ``issued_date`` (str, ISO
        format) and ``total_amount_thousand`` (int).
    """
    return list_bond_issues_for_company(company_id)


@make_tool
def get_issue_total_amount_tool(issue_id: int) -> int:  # noqa: D401
    """Return the total face value for a specific bond *issue_id*.

    Args:
        issue_id (int): Primary key of the row in ``bond_issues`` whose total
            amount you want.

    Returns:
        int: The face value of the bond issue expressed in **thousands of US
        dollars**.
    """
    return get_issue_total_amount(issue_id)


@make_tool
def list_tranches_for_issue_tool(issue_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Retrieve every tranche that belongs to a given *issue_id*.

    Args:
        issue_id (int): Primary key of the parent bond issue.

    Returns:
        List[Dict[str, Any]]: Each dict exposes ``tranche_id`` (int),
        ``tranche_name`` (str), ``interest_rate`` (float, as a %),
        ``due_year`` (int) and ``amount_thousand`` (int).
    """
    return list_tranches_for_issue(issue_id)

# ---------------------------------------------------------------------------
# Distractor helpers – they are exported to the agent but not required for the
# optimal solution path.  They *still* need fully-specified docstrings so the
# JSON schemas can be built.
# ---------------------------------------------------------------------------

@make_tool
def list_all_companies_tool() -> List[str]:  # noqa: D401
    """Return the legal name of every company present in the database.

    Returns:
        List[str]: Sorted list of company names.
    """
    return list_all_companies()


@make_tool
def list_issues_due_in_year_tool(year: int) -> List[Dict[str, Any]]:  # noqa: D401
    """List bond issues that have **any** tranche maturing in *year*.

    Args:
        year (int): Calendar year (e.g., 2025) to filter on.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``issue_id`` (int),
        ``company_name`` (str), ``series_name`` (str) and
        ``total_amount_thousand`` (int).
    """
    return list_issues_due_in_year(year)

###############################################################################
# 🤖  Build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name (str): Identifier passed to the LLM backend (e.g.,
            ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the chosen LLM provider.
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance ready to execute.
    """
    tools: List[Tool] = [
        find_company_by_name_tool,
        list_bond_issues_for_company_tool,
        get_issue_total_amount_tool,
        list_tranches_for_issue_tool,
        # Distractors
        list_all_companies_tool,
        list_issues_due_in_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# 🏃‍♂️  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the Entergy bond-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool history")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
