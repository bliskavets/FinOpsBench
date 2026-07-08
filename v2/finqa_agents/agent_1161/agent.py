import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependencies
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel      # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – ensured in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it via\n"
        "   pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_period_ids_between,
    get_period_label,
    get_period_date_range,
    get_repurchase_statistics,
    compute_cash_outflow,
    usd_to_millions,
    list_board_authorisations,
    get_total_authorised_amount,
)

###############################################################################
# A NOTE ON DOCSTRINGS / JSON SCHEMA GENERATION                               #
# ---------------------------------------------------------------------------#
# smolagents derives the JSON schema for each tool from the docstring. Every  #
# *parameter* appearing in the function signature *must* be explicitly        #
# documented, otherwise an exception is raised at import-time.  Therefore we  #
# make sure that every wrapper below has a Google-style "Args:" section (or   #
# alternatively uses :param: directives).                                      #
###############################################################################

# ---------------------------------------------------------------------------
# Core tools required for the optimal reasoning chain
# ---------------------------------------------------------------------------

@_make_tool
def list_period_ids_between_tool(start_date: str, end_date: str) -> List[int]:
    """Return IDs of fiscal periods whose window lies fully inside a date span.

    Args:
        start_date: Inclusive *start* of the range (ISO-8601, e.g. "2018-09-30").
        end_date:   Inclusive *end* of the range (ISO-8601, e.g. "2018-12-29").

    Returns:
        A list of integer identifiers (period_id) ordered chronologically.
    """
    return list_period_ids_between(start_date, end_date)


@_make_tool
def get_period_label_tool(period_id: int) -> str:
    """Translate a *period_id* into its human-readable label.

    Args:
        period_id: Integer identifier obtained from ``list_period_ids_between_tool``.

    Returns:
        The period label, e.g. "Sep 30 2018 – Nov 3 2018".
    """
    return get_period_label(period_id)


@_make_tool
def get_period_date_range_tool(period_id: int) -> Tuple[str, str]:
    """Return the (start_date, end_date) tuple for the supplied *period_id*.

    Args:
        period_id: Identifier of the fiscal period.

    Returns:
        A tuple ``(start_date, end_date)`` where both elements are ISO-8601 strings.
    """
    return get_period_date_range(period_id)


@_make_tool
def get_repurchase_statistics_tool(period_id: int) -> Dict[str, float]:
    """Fetch share-repurchase stats for a given fiscal period.

    Args:
        period_id: Identifier of the fiscal period.

    Returns:
        A dictionary with keys ``shares_purchased`` (int) and ``average_price`` (float).
    """
    return get_repurchase_statistics(period_id)


@_make_tool
def compute_cash_outflow_tool(period_id: int) -> float:
    """Compute the *cash* (USD) spent during a fiscal period.

    Args:
        period_id: Identifier of the fiscal period.

    Returns:
        Cash outflow in **US dollars** (float).
    """
    return compute_cash_outflow(period_id)


@_make_tool
def usd_to_millions_tool(amount_usd: float) -> float:
    """Convert a dollar amount into millions of US dollars.

    Args:
        amount_usd: Monetary amount expressed in US dollars.

    Returns:
        Same amount expressed in *millions* of US dollars (float).
    """
    return usd_to_millions(amount_usd)

# ---------------------------------------------------------------------------
# Supplementary / distracting tools (not needed for the optimal plan)
# ---------------------------------------------------------------------------

@_make_tool
def list_board_authorisations_tool() -> List[Tuple[str, float]]:
    """List board-authorised share-repurchase programmes.

    Returns:
        A list of ``(board_date, authorised_amount_millions)`` tuples.
    """
    return list_board_authorisations()


@_make_tool
def get_total_authorised_amount_tool() -> float:
    """Return the aggregate board-authorised repurchase capacity.

    Returns:
        Total authorised amount in *millions* of US dollars.
    """
    return get_total_authorised_amount()

###############################################################################
# Build the ToolCallingAgent                                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name:  OpenAI chat-model identifier.
        api_key:     OpenAI API key.  If *None*, the env-var is used.
        api_base:    Optional base URL for OpenAI-compatible endpoints.

    Returns:
        An instance of ``ToolCallingAgent`` ready to ``run()``.
    """

    tool_registry: List[Tool] = [
        list_period_ids_between_tool,
        get_period_label_tool,
        get_period_date_range_tool,
        get_repurchase_statistics_tool,
        compute_cash_outflow_tool,
        usd_to_millions_tool,
        # Distractions
        list_board_authorisations_tool,
        get_total_authorised_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# Command-line interface                                                     #
###############################################################################

def main() -> None:  # noqa: D401 (imperative mood)
    """Run the share-repurchase QA agent and save its output files."""

    parser = argparse.ArgumentParser(description="Run the share-repurchase QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL override (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
