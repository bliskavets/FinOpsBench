import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# Third-party dependency – the lightweight agent framework used at evaluation
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation infra provides it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives that actually talk to the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_subcategories_for_category,
    get_income_category_id,
    get_income_amount,
    sum_numbers,
    # Distraction helpers – present to enlarge the search-space
    list_risk_metrics,
    get_risk_metric_value,
)

###############################################################################
# 1. Wrap each python function above in a smolagents-compatible Tool object  #
###############################################################################


@_make_tool
def list_subcategories_for_category_tool(category: str) -> List[str]:
    """Return available *sub-categories* for the supplied high-level category.

    Args:
        category: A broad income category such as ``"noninterest"`` or
            ``"interest"``.

    Returns:
        A list of sub-category names (strings) that exist for the given
        category, sorted alphabetically.
    """

    return list_subcategories_for_category(category)


@_make_tool
def get_income_category_id_tool(category: str, subcategory: str) -> int:
    """Fetch the surrogate ``category_id`` for a *(category, subcategory)* pair.

    Args:
        category: High-level income bucket (e.g. ``"noninterest"``).
        subcategory: Finer-grain label belonging to *category* (e.g. ``"total"``).

    Returns:
        Integer primary-key that uniquely identifies the pair inside the
        ``income_categories`` table.
    """

    return get_income_category_id(category, subcategory)


@_make_tool
def get_income_amount_tool(category_id: int, fiscal_year: int) -> int:
    """Return the amount, in millions, for a given *category_id* and year.

    Args:
        category_id: Surrogate key obtained from
            ``get_income_category_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g., ``2013``).

    Returns:
        Integer amount expressed in millions of U.S. dollars.
    """

    return get_income_amount(category_id, fiscal_year)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Add up a list of integers and return their sum.

    Args:
        numbers: Sequence of integer values to be summed.

    Returns:
        Single integer representing ``sum(numbers)``.
    """

    return sum_numbers(numbers)

###############################################################################
# 2.  Distraction / auxiliary tools – not required for the optimal solution  #
###############################################################################


@_make_tool
def list_risk_metrics_tool() -> List[str]:
    """Return the set of distinct risk-metric names available.

    Returns:
        A list of metric identifiers such as ``"VaR"`` or ``"CET1"``.
    """

    return list_risk_metrics()


@_make_tool
def get_risk_metric_value_tool(metric_name: str, fiscal_year: int) -> float:
    """Fetch a specific risk-metric figure (purely a distractor).

    Args:
        metric_name: The metric to retrieve (must exist in the DB).
        fiscal_year: Four-digit year for which to obtain the value.

    Returns:
        The metric value as a floating-point number.
    """

    return get_risk_metric_value(metric_name, fiscal_year)


###############################################################################
# 3.  Helper: assemble a ToolCallingAgent wired to the above tool objects    #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return the fully-wired *ToolCallingAgent* instance."""

    tools = [
        list_subcategories_for_category_tool,
        get_income_category_id_tool,
        get_income_amount_tool,
        sum_numbers_tool,
        # Distractions
        list_risk_metrics_tool,
        get_risk_metric_value_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        return_full_result=True,
    )
    return agent


###############################################################################
# 4.  CLI entry-point                                                      #
###############################################################################

def main() -> None:  # noqa: D401 – imperative style is fine
    """Run the LLM agent and dump both answer and verbose trace to disk."""

    parser = argparse.ArgumentParser(description="Run the PNC-trading QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the model's *final answer*")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise the conversation/messages for debugging – ensure JSON serialisable
    verbose_payload: dict[str, Any] = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
