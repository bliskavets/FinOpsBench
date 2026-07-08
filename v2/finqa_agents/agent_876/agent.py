import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel      # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – runtime environment should provide it
    raise ImportError(
        "The 'smolagents' package is required but was not found. Install it with\n"
        "    pip install smolagents\n"
        "before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset                 
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_types,
    get_obligation_id_by_name,
    get_obligation_amount_by_id,
    get_bucketed_breakdown,
    compute_total_of_included_obligations,
    get_published_grand_total,
    list_all_transactions,
    get_company_overview,
)

###############################################################################
# Tool wrappers – these are exposed to the LLM via smolagents                 #
###############################################################################


@_make_tool
def list_obligation_types_tool(only_in_total: bool = False) -> List[str]:
    """Return the names of contractual-obligation categories.

    Args:
        only_in_total: If *True*, return only those obligations that the company
            designates as contributing to its published aggregate total.  If
            *False* (default), include *all* obligation names.

    Returns:
        A list with the obligation names (strings).
    """
    return list_obligation_types(only_in_total)


@_make_tool
def get_obligation_id_by_name_tool(name: str) -> int:
    """Look up the internal identifier for a given obligation name.

    Args:
        name: Human-readable obligation name (case-insensitive), e.g.
            ``"long-term debt"``.

    Returns:
        The *item_id* (integer primary key) associated with *name*.
    """
    return get_obligation_id_by_name(name)


@_make_tool
def get_obligation_amount_by_id_tool(item_id: int) -> float:
    """Return the aggregate amount for the obligation specified by *item_id*.

    Args:
        item_id: Primary-key identifier obtained from
            ``get_obligation_id_by_name_tool``.

    Returns:
        The dollar amount (in **millions of USD**) for that obligation.
    """
    return get_obligation_amount_by_id(item_id)


@_make_tool
def get_bucketed_breakdown_tool(name: str) -> Dict[str, float]:
    """Return the maturity-bucket breakdown for the specified obligation.

    Args:
        name: Obligation name (e.g., ``"fixed rate interest"``).

    Returns:
        A mapping ``{bucket -> amount}`` where *bucket* is a string such as
        ``"<1y"`` or ``"1-3y"`` and *amount* is a float (millions USD).
    """
    return get_bucketed_breakdown(name)


@_make_tool
def compute_total_of_included_obligations_tool() -> float:
    """Compute the grand total across obligations flagged as *included*.

    This *ignores* the dedicated summary row and instead sums only those rows
    where `include_in_total = 1`.

    Returns:
        The dynamically calculated grand total (millions of USD).
    """
    return compute_total_of_included_obligations()


@_make_tool
def get_published_grand_total_tool() -> float:
    """Return the amount recorded in the dedicated ``"total"`` summary row.

    Returns:
        The published grand-total figure (millions of USD).
    """
    return get_published_grand_total()

###############################################################################
# Supplementary / distraction tools – **not required** for the optimal path  #
###############################################################################


@_make_tool
def list_all_transactions_tool(limit: int = 5) -> List[Tuple]:
    """Return a sample of arbitrary accounting transactions.

    Args:
        limit: Maximum number of transactions to return.

    Returns:
        A list of tuples ``(id, txn_date, description, amount)``.  These data
        are irrelevant to the contractual-obligations question and are offered
        merely as potential distractions.
    """
    return list_all_transactions(limit)


@_make_tool
def get_company_overview_tool() -> Dict[str, str]:
    """Return a minimal overview (ticker & name) of the placeholder company.

    Returns:
        A dictionary with keys ``{"ticker", "name"}``.
    """
    return get_company_overview()

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Chat-model identifier compatible with the OpenAI API.
        api_key:    OpenAI API key.
        api_base:   Optional non-default API endpoint (e.g., Azure, local proxy).

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """

    tool_registry: List[Tool] = [
        list_obligation_types_tool,
        get_obligation_id_by_name_tool,
        get_obligation_amount_by_id_tool,
        get_bucketed_breakdown_tool,
        compute_total_of_included_obligations_tool,
        get_published_grand_total_tool,
        list_all_transactions_tool,
        get_company_overview_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        verbosity_level=20,  # increase for more granular logs
        return_full_result=True,
    )
    return agent

###############################################################################
# Command-line interface                                                      #
###############################################################################

def main() -> None:
    """Run the ToolCallingAgent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="File where verbose reasoning / tool calls will be saved (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI compatible base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs (ensure parent dirs exist when necessary)
    for path_str in (args.output, args.output_verbose):
        out_path = Path(path_str)
        if out_path.parent != Path('.'):
            out_path.parent.mkdir(parents=True, exist_ok=True)

    Path(args.output).write_text(final_answer)
    # Serialise full agent result (fallback to str for non-JSON-serialisable fields)
    Path(args.output_verbose).write_text(json.dumps(agent_result, default=str, indent=2))


if __name__ == "__main__":
    main()
