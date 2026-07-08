import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in the eval environment
    raise SystemExit(
        "The 'smolagents' package is required to run agent.py. Install it via\n"
        "    pip install smolagents\n"
        "and retry."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_maturity_labels as _list_maturity_labels,
    get_maturity_amount as _get_maturity_amount,
    list_debt_categories as _list_debt_categories,
    list_metrics_for_category as _list_metrics_for_category,
    get_debt_amount as _get_debt_amount,
    compute_percentage as _compute_percentage,
    list_adjustments as _list_adjustments,
    get_adjustment_amount as _get_adjustment_amount,
)

###############################################################################
# Wrap helper functions as *smolagents* tools (docstrings **must** include
# explicit Args / Returns sections so that smolagents can auto-generate a JSON
# schema for each function).                                                  #
###############################################################################

@make_tool
def list_maturity_labels() -> List[str]:
    """Return every label stored in the company's maturities schedule.

    Returns:
        A list of maturity-schedule labels (e.g., ["2008", "total_maturities" …]).
    """
    return _list_maturity_labels()


@make_tool
def get_maturity_amount(label: str) -> Optional[int]:
    """Fetch the amount (in thousands of USD) for a given maturity label.

    Args:
        label: The maturity label to look up (case-insensitive), such as
            "total_maturities" or a specific year like "2009".

    Returns:
        The amount expressed in thousands of USD if the label exists, otherwise
        ``None``.
    """
    return _get_maturity_amount(label)


@make_tool
def list_debt_categories() -> List[str]:
    """List every debt-category name stored in the database.

    Returns:
        A list of debt-category names, e.g.,
        ["Senior Notes Payable and Other Debt", "Convertible Notes", …].
    """
    return _list_debt_categories()


@make_tool
def list_metrics_for_category(category_name: str) -> List[str]:
    """Return the set of metric names recorded for a given debt category.

    Args:
        category_name: The exact name of the debt category whose metrics you
            wish to inspect (case-insensitive).

    Returns:
        A list of metric identifiers for that category (e.g., ["total", "face_value"].)
    """
    return _list_metrics_for_category(category_name)


@make_tool
def get_debt_amount(category_name: str, metric: str = "total") -> Optional[int]:
    """Retrieve an amount (in thousands USD) for *metric* of *category_name*.

    Args:
        category_name: The debt category to query (case-insensitive).
        metric:        The metric within that category – defaults to ``"total"``.

    Returns:
        The requested amount (thousands USD) if present, else ``None``.
    """
    return _get_debt_amount(category_name, metric)


@make_tool
def compute_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Compute ``(numerator / denominator) × 100`` and format the result.

    Args:
        numerator:  The value that will be divided by ``denominator``.
        denominator: The value that will divide ``numerator``. Must be non-zero.
        decimals:   Number of decimal places to keep (default = 1).

    Returns:
        A string containing the percentage, suffixed with "%" – e.g., "99.6%".
    """
    return _compute_percentage(numerator, denominator, decimals)

# ---------------------------------------------------------------------------
# Distractor tools – *not* required for the optimal plan                      #
# ---------------------------------------------------------------------------

@make_tool
def list_adjustments() -> List[str]:
    """Return all adjustment names stored in the *adjustments* table (distractor).

    Returns:
        A list of adjustment entry names.
    """
    return _list_adjustments()


@make_tool
def get_adjustment_amount(name: str) -> Optional[int]:
    """Get the numeric amount for a specific adjustment entry (distractor).

    Args:
        name: The adjustment name whose amount you wish to retrieve.

    Returns:
        The adjustment's amount (could be negative) or ``None`` if not found.
    """
    return _get_adjustment_amount(name)

###############################################################################
# JSON-serialisation helpers                                                  #
###############################################################################

def _json_safe(obj: Any) -> Any:
    """Convert non-serialisable objects into JSON-friendly representations."""
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(x) for x in obj]
    return str(obj)

###############################################################################
# Construct the ToolCallingAgent                                             #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent pre-wired with the full toolset."""

    toolset = [
        list_maturity_labels,
        get_maturity_amount,
        list_debt_categories,
        list_metrics_for_category,
        get_debt_amount,
        compute_percentage,
        # distractors
        list_adjustments,
        get_adjustment_amount,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,       # generous upper-bound
        verbosity_level=20, # capture detailed trace for debugging
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401  – script entry-point
    """Run the LLM agent on the supplied system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Prepare verbose payload (ensure every element is JSON-serialisable)
    verbose_payload = {
        "output": final_answer,
        "tool_history": _json_safe(getattr(result, "tool_calls", None) or getattr(result, "calls", None) or getattr(result, "steps", None) or getattr(result, "tool_usage", None)),
        "messages": _json_safe(getattr(result, "messages", None)),
    }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=_json_safe))


if __name__ == "__main__":
    main()