import argparse
import json
from pathlib import Path
from typing import List, Any, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in the execution environment. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_share_classes_for_year,
    get_total_dividends_millions,
    list_dividend_declaration_ids,
    get_dividend_rate_id,
    get_dividend_rate_amount_usd,
    list_performance_indices,
    get_index_values,
)

###############################################################################
# Tool wrappers – these are the callables exposed to the LLM agent.           #
# Each wrapper *must* have a fully-specified docstring for every argument.    #
###############################################################################

@_make_tool
def list_share_classes_for_year_tool(fiscal_year: int) -> List[str]:
    """Return the share-class names that have any dividend declarations.

    Args:
        fiscal_year: Four-digit fiscal year, e.g. ``2012``.

    Returns:
        A list such as ``["common", "preferred"]``.
    """
    return list_share_classes_for_year(fiscal_year)


@_make_tool
def get_total_dividends_millions_tool(fiscal_year: int, share_class: str) -> float:
    """Return the aggregate dividends (in **millions** USD) for a year/class.

    Args:
        fiscal_year: Four-digit fiscal year, e.g. ``2012``.
        share_class: Share-class label, e.g. ``"common"`` or ``"preferred"``.

    Returns:
        Total dividends *in millions of USD* for the specified parameters.
    """
    return get_total_dividends_millions(fiscal_year, share_class)


@_make_tool
def list_dividend_declaration_ids_tool(fiscal_year: int, share_class: str) -> List[int]:
    """List the database IDs for dividend declarations for a year/class.

    Args:
        fiscal_year: Four-digit fiscal year, e.g. ``2012``.
        share_class: Share-class label, e.g. ``"common"``.

    Returns:
        A list of integer ``decl_id`` values ordered by fiscal quarter.
    """
    return list_dividend_declaration_ids(fiscal_year, share_class)


@_make_tool
def get_dividend_rate_id_tool(declaration_id: int) -> int:
    """Given a *declaration* ID, return the associated *rate* ID.

    Args:
        declaration_id: Primary-key value from ``dividend_declarations``.

    Returns:
        The corresponding integer ``rate_id`` foreign key.
    """
    return get_dividend_rate_id(declaration_id)


@_make_tool
def get_dividend_rate_amount_usd_tool(rate_id: int) -> float:
    """Return the per-share dividend amount in USD for a given rate ID.

    Args:
        rate_id: Primary-key value from ``dividend_rates``.

    Returns:
        Per-share dividend amount (USD).
    """
    return get_dividend_rate_amount_usd(rate_id)

###############################################################################
# Distractor / reference tools – not required for the optimal reasoning path
###############################################################################

@_make_tool
def list_performance_indices_tool() -> List[str]:
    """List the names of all stock / industry indices present in the database.

    Returns:
        A list of index names (strings). This is **not** required for the
        dividend computation and exists only as a potential distraction.
    """
    return list_performance_indices()


@_make_tool
def get_index_values_tool(index_name: str, limit: int = 5) -> List[List[Any]]:
    """Fetch recent (date, value) pairs for a performance index (noise only).

    Args:
        index_name: Name of the index obtained via ``list_performance_indices``.
        limit: Maximum number of rows to return (default = 5).

    Returns:
        A list of ``[date_iso, value_float]`` pairs. Irrelevant to the target
        question – included to increase environment complexity.
    """
    return get_index_values(index_name, limit)

###############################################################################
# Helper – Build the ToolCallingAgent                                          
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a ``ToolCallingAgent`` wired up with our tool wrappers.

    Args:
        model_name: The underlying chat-model identifier (e.g. ``"gpt-3.5-turbo"``).
        api_key: Optional API key for the chosen provider.
        api_base: Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` ready to run.
    """

    tool_objs: List[Tool] = [
        list_share_classes_for_year_tool,
        get_total_dividends_millions_tool,
        list_dividend_declaration_ids_tool,
        get_dividend_rate_id_tool,
        get_dividend_rate_amount_usd_tool,
        # Distractors
        list_performance_indices_tool,
        get_index_values_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,       # Verbose for debugging; evaluator may ignore.
        return_full_result=True,  # We want messages + output for logging.
    )
    return agent

###############################################################################
# CLI entry-point                                                             
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the dividend-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the API endpoint")
    parser.add_argument("--output", required=True, help="Destination file for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing verbose agent trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [str(m) for m in getattr(run_result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
