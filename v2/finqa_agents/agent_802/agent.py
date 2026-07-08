import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – the evaluation server is expected to pre-install it.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – surfaced during evaluation
    raise ImportError(
        "The 'smolagents' package is required at runtime. Install with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Task-specific business logic lives in *tools_augmented.py*.
# We wrap each raw function with @tool so that the LLM can invoke it.
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies as _search_companies,
    get_net_revenue as _get_net_revenue,
    get_net_income as _get_net_income,
    calc_difference as _calc_difference,
    calc_sum as _calc_sum,
    # Distraction helpers
    get_ebitda as _get_ebitda,
    list_available_metrics as _list_available_metrics,
)

###############################################################################
# Tool wrappers – **include full docstrings with argument descriptions**      #
###############################################################################

@make_tool
def search_companies(keyword: str) -> List[str]:
    """Search company names.

    Args:
        keyword: Sub-string to look for (case-insensitive).

    Returns:
        A list of company names that contain *keyword*.
    """
    return _search_companies(keyword)


@make_tool
def get_net_revenue(company_name: str, year: int) -> float:
    """Retrieve net revenue.

    Args:
        company_name: Exact name of the company as stored in the database.
        year: Fiscal year (e.g., 2016).

    Returns:
        Net revenue expressed in millions of USD.
    """
    return _get_net_revenue(company_name, year)


@make_tool
def get_net_income(company_name: str, year: int) -> float:
    """Retrieve net income.

    Args:
        company_name: Exact name of the company as stored in the database.
        year: Fiscal year (e.g., 2015).

    Returns:
        Net income expressed in millions of USD.
    """
    return _get_net_income(company_name, year)


@make_tool
def calc_difference(value_later: float, value_earlier: float) -> float:
    """Compute a simple arithmetic difference.

    Args:
        value_later: The later (or minuend) value.
        value_earlier: The earlier (or subtrahend) value.

    Returns:
        value_later minus value_earlier.
    """
    return _calc_difference(value_later, value_earlier)


@make_tool
def calc_sum(a: float, b: float) -> float:
    """Add two numbers.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        The arithmetic sum *a + b*.
    """
    return _calc_sum(a, b)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal path         #
###############################################################################

@make_tool
def get_ebitda(company_name: str, year: int) -> float:
    """Retrieve EBITDA (distractor).

    Args:
        company_name: Company name.
        year: Fiscal year.

    Returns:
        EBITDA in millions of USD.
    """
    return _get_ebitda(company_name, year)


@make_tool
def list_available_metrics(company_name: str) -> List[str]:
    """List all financial metrics stored for a company (distractor).

    Args:
        company_name: Company whose metrics you want to enumerate.

    Returns:
        A list of metric names.
    """
    return _list_available_metrics(company_name)


# ---------------------------------------------------------------------------
# Helper that wires everything into a ToolCallingAgent instance.
# ---------------------------------------------------------------------------

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ready-to-run agent.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key: OpenAI API key (optional – may be sourced from env vars).
        api_base: Alternative API base URL (optional).

    Returns:
        An instance of smolagents.ToolCallingAgent.
    """

    tool_set = [
        search_companies,
        get_net_revenue,
        get_net_income,
        calc_difference,
        calc_sum,
        # extras ----------------------------------------------------------
        get_ebitda,
        list_available_metrics,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_set,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – used by the evaluation harness.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    # 3️⃣  Execute the agent
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_json = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_json, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
