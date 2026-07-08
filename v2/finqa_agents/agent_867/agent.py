import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in eval environment
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    list_all_peer_groups,
    get_company_cumulative_return,
    get_peer_group_members,
    get_peer_group_average_cumulative_return,
    get_random_financial_quote,
)

###############################################################################
#                          Tool wrappers (with rich docstrings)              #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of **all** company names present in the database."""

    return list_all_companies()


@_make_tool
def list_all_peer_groups_tool() -> List[str]:
    """Return an alphabetically sorted list of **all** peer-group names present in the database."""

    return list_all_peer_groups()


@_make_tool
def get_company_cumulative_return_tool(company_name: str, year: int) -> Optional[float]:
    """Return the $100-based cumulative total-return for a given company and year.

    Args:
        company_name: Exact (or case-insensitive) company name – e.g. ``"cme group inc."``.
        year: Four-digit fiscal year – e.g. ``2010``.

    Returns:
        The cumulative-return value, or ``None`` if the record is missing.
    """

    return get_company_cumulative_return(company_name, year)


@_make_tool
def get_peer_group_members_tool(group_name: str, year: int) -> List[str]:
    """List the companies that belong to a peer group during a specified year.

    Args:
        group_name: Name of the peer group – e.g. ``"new peer group"``.
        year: Four-digit fiscal year to test group membership.

    Returns:
        Alphabetically sorted list with the member-company names. An empty list if the
        group does not exist or has no members for that year.
    """

    return get_peer_group_members(group_name, year)


@_make_tool
def get_peer_group_average_cumulative_return_tool(group_name: str, year: int) -> Optional[float]:
    """Compute the arithmetic mean of cumulative returns for *all* members of a peer group.

    Args:
        group_name: Name of the peer group to analyse.
        year: Fiscal year for which the calculation is performed.

    Returns:
        The average cumulative-return value or ``None`` if no data is available.
    """

    return get_peer_group_average_cumulative_return(group_name, year)


# -------------------------- entertainment / noise ---------------------------
@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random Wall-Street quote (useful only for comic relief)."""

    return get_random_financial_quote()

###############################################################################
#                               Agent builder                                #
###############################################################################

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* wired to the tools declared above."""

    tools: List[Tool] = [
        list_all_companies_tool,
        list_all_peer_groups_tool,
        get_company_cumulative_return_tool,
        get_peer_group_members_tool,
        get_peer_group_average_cumulative_return_tool,
        get_random_financial_quote_tool,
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
#                                    CLI                                     #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Read prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "final_answer": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
