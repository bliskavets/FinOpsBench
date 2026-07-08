import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError("The 'smolagents' package is required. Install via 'pip install smolagents'.") from exc

# ---------------------------------------------------------------------------
# Domain-specific functions coming from our *augmented* tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_categories_for_classification,
    get_amount,
    sum_amounts_for_classification,
    read_year_summary,
    compute_percentage,
    get_short_term_only_total,
    list_noise_categories,
)

# ---------------------------------------------------------------------------
#  Wrap the domain functions with smolagents' @tool decorator.  Each wrapper
#  MUST contain a docstring that documents *all* arguments so that smolagents
#  can derive an OpenAI-compatible JSON schema.  Missing argument descriptions
#  were the root-cause of the previous crash.
# ---------------------------------------------------------------------------

@_tool
def list_available_years_tool() -> List[int]:
    """Return the fiscal years for which *any* disclosure data exist in the DB."""
    return list_available_years()


@_tool
def list_categories_for_classification_tool(year: int, classification: str) -> List[str]:
    """Return obligation category labels for a given year / classification.

    Args:
        year: Fiscal year of interest (e.g., 2006).
        classification: One of {"long_term", "current_component", "short_term_only", "noise"}.
    Returns:
        A list of category names that meet the criteria.
    """
    return list_categories_for_classification(year, classification)


@_tool
def get_amount_tool(year: int, category_label: str) -> int:
    """Return the outstanding amount (in *thousands* of USD) for a single obligation.

    Args:
        year: Fiscal year of interest (e.g., 2006).
        category_label: Exact category description as stored in the DB.
    Returns:
        Amount outstanding (thousands of USD).  If the pair is absent, **0** is returned
        to avoid nulls in the JSON schema.
    """
    val = get_amount(year, category_label)
    return 0 if val is None else val


@_tool
def sum_amounts_for_classification_tool(year: int, classification: str) -> int:
    """Aggregate the outstanding amounts for *all* obligations of the specified classification.

    Args:
        year: Fiscal year (e.g., 2006).
        classification: One of {"long_term", "current_component", "short_term_only", "noise"}.
    Returns:
        Sum of amounts in thousands of USD (0 when no rows match).
    """
    return sum_amounts_for_classification(year, classification)


@_tool
def read_year_summary_tool(year: int) -> Dict[str, int]:
    """Retrieve the pre-computed year summary, if available.

    Args:
        year: Fiscal year (e.g., 2006).
    Returns:
        Dict with keys ``total_outstanding`` and ``current_component``.  An empty
        dict is returned when the year is missing.
    """
    summary = read_year_summary(year)
    return {} if summary is None else summary


@_tool
def compute_percentage_tool(numerator: int, denominator: int, precision: int = 2) -> float:
    """Compute (numerator / denominator) × 100.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction (must be non-zero).
        precision: Number of decimal places to round to (default 2).
    Returns:
        Percentage value rounded to ``precision`` decimal places.
    """
    return compute_percentage(numerator, denominator, precision)


@_tool
def get_short_term_only_total_tool(year: int) -> int:
    """Return the aggregate of obligations classified strictly as *short-term-only*.

    Args:
        year: Fiscal year of interest.
    Returns:
        Sum of amounts (thousands of USD) for rows where classification == "short_term_only".
    """
    return get_short_term_only_total(year)


@_tool
def list_noise_categories_tool(year: int) -> List[str]:
    """List category labels tagged as 'noise' for the supplied fiscal year.

    Args:
        year: Fiscal year (e.g., 2006).
    Returns:
        List of category labels that are intentionally irrelevant/distracting.
    """
    return list_noise_categories(year)


# All wrapped Tool objects go into this list (order immaterial).
TOOLS = [
    list_available_years_tool,
    list_categories_for_classification_tool,
    get_amount_tool,
    sum_amounts_for_classification_tool,
    read_year_summary_tool,
    compute_percentage_tool,
    get_short_term_only_total_tool,
    list_noise_categories_tool,
]

# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent wired to the tools above
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the smolagents ToolCallingAgent.

    Args:
        model_name: Chat model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key: API key for the provider (propagated to smolagents' OpenAIModel).
        api_base: Optional custom base URL for the API provider.
    Returns:
        Configured ToolCallingAgent instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,  # generous step budget
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    """Run the agent and persist both the final answer and the verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump the agent's full trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name (OpenAI chat model)")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # Build and run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
