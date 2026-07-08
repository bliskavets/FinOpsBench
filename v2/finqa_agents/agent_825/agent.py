import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError:  # pragma: no cover – test-environment might lack smolagents
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helper functions (wrapped later as tools)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_categories,
    get_category_details,
    get_categories_by_type,
    list_payment_periods,
    describe_payment_period,
    get_payment_amount,
    get_average_interest_rate_on_debt,
    list_recent_refinancing_transactions,
)

# We use smolagents.tools.tool only if smolagents is present; otherwise fall back
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover
    def _make_tool(fn):  # type: ignore
        return fn

# ---------------------------------------------------------------------------
# Tool wrappers (smolagents needs docstrings to infer JSON-schema)
# ---------------------------------------------------------------------------

@_make_tool
def list_obligation_categories_tool() -> List[str]:
    """Return every obligation category name present in the disclosure table.

    Returns:
        A list of category names (strings) sorted alphabetically.
    """
    return list_obligation_categories()


@_make_tool
def get_category_details_tool(category_name: str) -> Dict[str, str]:
    """Retrieve metadata describing a specific obligation category.

    Args:
        category_name: Exact textual name as returned by
            `list_obligation_categories_tool`.

    Returns:
        Dict with keys:
            • obligation_type – high-level grouping such as "debt", "lease", ...
            • notes            – free-text disclosure notes.
    """
    return get_category_details(category_name)


@_make_tool
def get_categories_by_type_tool(obligation_type: str) -> List[str]:
    """List all obligation categories that share the same obligation_type.

    Args:
        obligation_type: Value such as "debt", "lease".

    Returns:
        Alphabetically sorted list of category names.
    """
    return get_categories_by_type(obligation_type)


@_make_tool
def list_payment_periods_tool() -> List[str]:
    """Return the canonical labels for every payment-period bucket."""
    return list_payment_periods()


@_make_tool
def describe_payment_period_tool(label: str) -> Dict[str, Optional[int]]:  # type: ignore
    """Describe the fiscal-year boundaries for a period bucket.

    Args:
        label: A period label obtained from `list_payment_periods_tool`.

    Returns:
        Dict mapping start_fy / end_fy (integers or None).
    """
    return describe_payment_period(label)


@_make_tool
def get_payment_amount_tool(category_name: str, period_label: str) -> float:
    """Return the dollar amount (in millions) scheduled for a category/period.

    Args:
        category_name: Obligation category name.
        period_label:  Time-bucket label (e.g. "fiscal_2023_2024").

    Returns:
        Monetary amount expressed in millions of dollars.
    """
    return get_payment_amount(category_name, period_label)


# --------------------  Decoy / informational tools -------------------------

@_make_tool
def get_average_interest_rate_on_debt_tool() -> float:
    """Weighted-average coupon on outstanding debt (informational)."""
    return get_average_interest_rate_on_debt()


@_make_tool
def list_recent_refinancing_transactions_tool() -> List[Dict[str, str]]:
    """Provide summaries of recent debt-refinancing transactions (decoy)."""
    return list_recent_refinancing_transactions()


ALL_TOOL_OBJECTS = [
    list_obligation_categories_tool,
    get_category_details_tool,
    get_categories_by_type_tool,
    list_payment_periods_tool,
    describe_payment_period_tool,
    get_payment_amount_tool,
    get_average_interest_rate_on_debt_tool,
    list_recent_refinancing_transactions_tool,
]

# ---------------------------------------------------------------------------
# Mock-mode (deterministic) – avoids any LLM calls and uses reference plan
# ---------------------------------------------------------------------------

def _run_mock_mode() -> str:
    """Compute the correct answer via the reference implementation."""
    from correct_plan_augmented import compute_deferred_percentage  # local import

    pct = compute_deferred_percentage()
    return f"{pct:.2f}%"


# ---------------------------------------------------------------------------
# Helper: build a ToolCallingAgent when LLM execution is requested
# ---------------------------------------------------------------------------

def _build_tool_calling_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if ToolCallingAgent is None or OpenAIModel is None:
        raise RuntimeError("The 'smolagents' package is required for LLM execution but is not installed.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=ALL_TOOL_OBJECTS,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=0,
    )
    return agent


# ---------------------------------------------------------------------------
# Utility: convert ChatMessage objects (or any non-serialisable) to str
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[str]:
    """Convert a list of ChatMessage (or arbitrary) objects to plain strings."""
    return [str(m) for m in messages]


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and write outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose reasoning / trace")
    parser.add_argument("--model_name", default="mock", help="LLM model name ('mock' for deterministic mode)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if applicable)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if applicable)")
    args = parser.parse_args()

    # Read system prompt (kept for completeness even in mock mode)
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Decide execution path
    # ------------------------------------------------------------------
    if args.model_name.lower() == "mock":
        final_answer = _run_mock_mode()
        verbose_payload: Dict[str, Any] = {
            "mode": "mock",
            "final_answer": final_answer,
        }
    else:
        agent = _build_tool_calling_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = result.output.strip()
        verbose_payload = {
            "mode": "llm",
            "final_answer": final_answer,
            "messages": _serialise_messages(result.messages),
        }

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
