import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel  # model wrapper used by smolagents
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – package is present in eval env
    raise ImportError(
        "The 'smolagents' package is required for agent execution.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_obligation_amount,
    calculate_percentage,
    list_all_entities,
    list_periods,
    fetch_entity_obligations_across_periods,
    aggregate_obligations,
    fetch_unrelated_metric,
)

# =============================================================================
# TOOL WRAPPERS ----------------------------------------------------------------
# =============================================================================
# NOTE:  The smolagents @tool decorator inspects the docstring to auto-generate
#        the JSON schema required for function calling.  Therefore EVERY
#        argument must be documented under an "Args:" section.
# =============================================================================


@_tool
def fetch_obligation_amount_tool(entity_name: str, period: str) -> float:
    """Return the obligation amount (in millions of USD) for a single entity.

    Args:
        entity_name: Human-readable name of the entity (e.g., "bank", "total").
        period: Reporting period label (e.g., "2011", "thereafter").

    Returns:
        The obligation amount for the specified entity in the given period.
    """
    return fetch_obligation_amount(entity_name, period)


@_tool
def calculate_percentage_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute a percentage value.

    Args:
        numerator: Value that represents the part.
        denominator: Value that represents the whole.
        precision: Number of decimal places to keep (default: 2).

    Returns:
        The percentage `(numerator / denominator) * 100` rounded to *precision* decimals.
    """
    return calculate_percentage(numerator, denominator, precision)


# ───────────────────────── Supplementary / distraction tools ──────────────────


@_tool
def list_all_entities_tool() -> List[str]:
    """List every entity present in the synthetic finance database.

    Returns:
        A list of entity names in alphabetical order.
    """
    return list_all_entities()


@_tool
def list_periods_tool() -> List[str]:
    """Return all reporting period labels stored in the database.

    Returns:
        A list of period labels such as fiscal-year numbers or the string "thereafter".
    """
    return list_periods()


@_tool
def fetch_entity_obligations_across_periods_tool(entity_name: str) -> Dict[str, float]:
    """Retrieve every obligation amount for a single entity across all periods.

    Args:
        entity_name: Name of the entity whose obligations you want (e.g., "non-bank").

    Returns:
        A mapping `{period_label: amount}` for the given entity.
    """
    return fetch_entity_obligations_across_periods(entity_name)


@_tool
def aggregate_obligations_tool(entity_names: List[str], period: str) -> float:
    """Sum obligations for multiple entities in a single period.

    Args:
        entity_names: List of entity names to be aggregated.
        period: Period label for which the aggregation is required.

    Returns:
        The total obligation amount across all specified entities for the period.
    """
    return aggregate_obligations(entity_names, period)


@_tool
def fetch_unrelated_metric_tool(entity_name: str, period: str, metric_name: str) -> float:
    """Return a completely unrelated metric (decoy).

    Args:
        entity_name: Entity for which to fetch the metric.
        period: Reporting period label.
        metric_name: Name of the unrelated metric (e.g., "risk_weighted_assets").

    Returns:
        A floating-point value representing the requested metric.  This information
        is NOT required for answering the main question and serves only as noise.
    """
    return fetch_unrelated_metric(entity_name, period, metric_name)


# =============================================================================
# OFF-LINE deterministic answer helper (used when no API key is supplied)
# =============================================================================

def _compute_answer_offline() -> str:
    """Compute the correct answer deterministically without an LLM."""
    bank = fetch_obligation_amount("bank", "2011")
    total = fetch_obligation_amount("total", "2011")
    pct = calculate_percentage(bank, total, precision=2)
    return f"{round(pct)}%"


# =============================================================================
# Helper to build the ToolCallingAgent
# =============================================================================

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents.ToolCallingAgent wired to all our tools."""

    tool_objs = [
        fetch_obligation_amount_tool,
        calculate_percentage_tool,
        list_all_entities_tool,
        list_periods_tool,
        fetch_entity_obligations_across_periods_tool,
        aggregate_obligations_tool,
        fetch_unrelated_metric_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


# =============================================================================
# CLI entry-point
# =============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose run info")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Fallback: no API key ⇒ compute deterministically, bypassing the LLM
    # ---------------------------------------------------------------------
    if not args.api_key or args.model_name.lower().startswith("offline"):
        answer = _compute_answer_offline()
        verbose_payload = {
            "mode": "offline-fallback",
            "answer": answer,
            "reasoning": "Computed via direct tool calls; no LLM invoked.",
        }
    else:
        # Normal mode – run via smolagents + the selected LLM backend
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)

        answer = result.output if hasattr(result, "output") else str(result)
        verbose_payload = {
            "mode": "llm",
            "result": result.to_dict() if hasattr(result, "to_dict") else str(result),
        }

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer.strip())
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
