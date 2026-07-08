import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Import *only* the public tool layer – these helpers know how to touch the DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    add_dollar_values as _add_dollar_values,
    aggregate_grant_metrics as _aggregate_grant_metrics,
    filter_plan_categories as _filter_plan_categories,
    get_metrics_snapshot as _get_metrics_snapshot,
    list_option_grants as _list_option_grants,
    list_plan_categories as _list_plan_categories,
    multiply as _multiply,
    round_to_dollars as _round_to_dollars,
)

###############################################################################
# 0️⃣  OFF-LINE, FULLY DETERMINISTIC SOLVER (no LLM required)                 #
###############################################################################

def _compute_answer_offline() -> int:
    """Return the numeric answer using only the public tool layer.

    The logic mirrors ``correct_plan_augmented.py`` so the script can be
    evaluated even when no network connectivity / LLM is available.
    """

    # 1. Verify the aggregated disclosure row exists.
    if "total" not in _list_plan_categories():
        raise RuntimeError("A 'total' category is required but not found in the DB.")

    # 2. Pull column (a) & (b).
    metrics = _get_metrics_snapshot("total")
    outstanding = metrics["outstanding_shares"]
    wavg_price = metrics["weighted_avg_price"]

    # 3. Compute proceeds and truncate to nearest $10 (historic convention).
    raw_dollars = _multiply(outstanding, wavg_price)
    proceeds = int((raw_dollars // 10) * 10)
    return proceeds


###############################################################################
# 1️⃣  LLM / TOOL-CALLING PATH (executed only when --model_name != offline)    #
###############################################################################

def _lazy_import_smolagents():
    """Import smolagents only when needed to keep offline mode lightweight."""
    try:
        from smolagents import Tool, ToolCallingAgent  # noqa: F401
        from smolagents.models import OpenAIModel
        from smolagents.tools import tool as _make_tool
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "The 'smolagents' package is required for online execution. "
            "Install it via `pip install smolagents` or run with --model_name offline."
        ) from exc
    return Tool, ToolCallingAgent, OpenAIModel, _make_tool


def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create and return a *smolagents* ToolCallingAgent wired to our helpers."""

    Tool, ToolCallingAgent, OpenAIModel, _make_tool = _lazy_import_smolagents()

    # --------------------------  TOOL WRAPPERS  ---------------------------

    @_make_tool
    def list_plan_categories_tool() -> List[str]:
        """Return every plan-category name present in the disclosure table."""
        return _list_plan_categories()

    @_make_tool
    def filter_plan_categories_tool(approved: Optional[int] = None) -> List[str]:
        """Filter plan categories by shareholder-approval flag.

        Args:
            approved: ``1`` to return only approved plans; ``0`` to return only
                       non-approved plans; ``None`` to return categories where
                       the flag is NULL (e.g., the aggregated *total* row).
        Returns:
            A list of plan-category names matching the filter.
        """
        return _filter_plan_categories(approved)

    @_make_tool
    def get_metrics_snapshot_tool(category: str) -> dict:
        """Return SEC disclosure metrics for *category*.

        Args:
            category: Exact plan-category name to query (e.g., ``"total"``).
        Returns:
            Dict with keys ``outstanding_shares``, ``weighted_avg_price`` and
            ``remaining_available``.
        """
        return _get_metrics_snapshot(category)

    @_make_tool
    def multiply_tool(shares: int, price: float) -> float:
        """Multiply shares × price ➜ dollars.

        Args:
            shares: Number of shares (integer).
            price:  Exercise price per share (float).
        Returns:
            Raw dollar amount (float).
        """
        return _multiply(shares, price)

    @_make_tool
    def round_to_dollars_tool(amount: float) -> int:
        """Round a dollar amount to the nearest whole dollar.

        Args:
            amount: Dollar value to round.
        Returns:
            Rounded whole-dollar integer.
        """
        return _round_to_dollars(amount)

    # -------------------- Distractor / optional helpers --------------------

    @_make_tool
    def list_option_grants_tool(category: str, limit: int = 100) -> list:
        """List individual option-grant lots for *category* (red herring).

        Args:
            category: Plan-category name.
            limit:    Maximum rows to return.
        Returns:
            A list of dicts representing grant lots.
        """
        return _list_option_grants(category, limit)

    @_make_tool
    def aggregate_grant_metrics_tool(category: str) -> dict:
        """Aggregate option grants to compute metrics (heavier path).

        Args:
            category: Plan-category name.
        Returns:
            Dict with keys ``outstanding_shares`` and ``weighted_avg_price``.
        """
        return _aggregate_grant_metrics(category)

    @_make_tool
    def add_dollar_values_tool(amounts: List[float]) -> float:
        """Sum a list of dollar amounts.

        Args:
            amounts: List of dollar amounts (floats).
        Returns:
            The sum of all items in *amounts* (float).
        """
        return _add_dollar_values(amounts)

    # ---------------------------------------------------------------------
    tool_objs = [
        list_plan_categories_tool,
        filter_plan_categories_tool,
        get_metrics_snapshot_tool,
        multiply_tool,
        round_to_dollars_tool,
        list_option_grants_tool,
        aggregate_grant_metrics_tool,
        add_dollar_values_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# 2️⃣  CLI ENTRY-POINT                                                       #
###############################################################################

def _serialize_messages(raw_msgs: Any) -> Any:
    """Best-effort conversion of *agent_result.messages* into JSON-serialisable form."""
    try:
        json.dumps(raw_msgs)
        return raw_msgs  # Already JSON-serialisable
    except TypeError:
        serialised = []
        for m in raw_msgs:
            serialised.append(m.__dict__ if hasattr(m, "__dict__") else str(m))
        return serialised


def main() -> None:  # noqa: D401
    """Run either the offline deterministic solver or the LLM agent."""

    parser = argparse.ArgumentParser(description="Run the tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls")
    parser.add_argument("--model_name", default="offline", help="LLM identifier – use 'offline' for deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM provider (if needed)")
    args = parser.parse_args()

    # Read system prompt (content only used in LLM mode)
    system_prompt_text = Path(args.system_prompt_file).read_text("utf-8")

    # ----------------------- Execution path selection -----------------------
    if args.model_name.lower() == "offline":
        answer_int = _compute_answer_offline()
        answer_str = str(answer_int)
        verbose_payload: Any = {
            "mode": "offline",
            "answer": answer_str,
            "steps": [
                "Used public tool functions to deterministically compute the answer without an LLM.",
            ],
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt_text)
        answer_str = agent_result.output.strip()
        verbose_payload = {
            "mode": "llm",
            "answer": answer_str,
            "messages": _serialize_messages(agent_result.messages),
        }

    # ---------------------------- Persist outputs ---------------------------
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
