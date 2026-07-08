import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: **smolagents**
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation infra will supply it
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the *augmented* toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_metrics,
    get_metric_id,
    list_years,
    get_year_id,
    lookup_amount,
    calculate_percentage_growth,
    format_percentage,
    get_random_financial_fact,
)

###############################################################################
# Tool wrappers – every public function below is exposed to the LLM agent.   #
# The Google-style "Args:"/"Returns:" sections are required by *smolagents*   #
###############################################################################


@_tool
def list_companies_tool() -> List[str]:
    """Return all company names stored in the finance database.

    Returns:
        List[str]: A sorted list of every company name present.
    """
    return list_companies()


@_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Convert a company name to its internal numeric identifier.

    Args:
        company_name (str): Exact company name as stored (case-sensitive).

    Returns:
        Optional[int]: Surrogate key for the company or ``None`` if unknown.
    """
    return get_company_id(company_name)


@_tool
def list_metrics_tool() -> List[str]:
    """Return every financial metric tracked in the database.

    Returns:
        List[str]: Sorted list of metric names, e.g. ``["revenue", ...]``.
    """
    return list_metrics()


@_tool
def get_metric_id_tool(metric_name: str) -> Optional[int]:
    """Translate a human-readable metric name to its numeric id.

    Args:
        metric_name (str): Metric label such as ``"revenue"``.

    Returns:
        Optional[int]: Surrogate key for the metric or ``None`` if missing.
    """
    return get_metric_id(metric_name)


@_tool
def list_years_tool() -> List[int]:
    """Return every fiscal year available in the database.

    Returns:
        List[int]: Years in ascending order (e.g. ``[2010, 2011, ...]``).
    """
    return list_years()


@_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Convert a calendar year to its internal identifier.

    Args:
        year (int): Four-digit calendar year, e.g. ``2014``.

    Returns:
        Optional[int]: Surrogate key for the year or ``None`` if absent.
    """
    return get_year_id(year)


@_tool
def lookup_amount_tool(company_id: int, metric_id: int, year_id: int) -> Optional[float]:
    """Retrieve the numeric amount (in millions USD) for a fact tuple.

    Args:
        company_id (int): ID from ``get_company_id_tool``.
        metric_id (int):  ID from ``get_metric_id_tool``.
        year_id   (int):  ID from ``get_year_id_tool``.

    Returns:
        Optional[float]: The requested amount or ``None`` if missing.
    """
    return lookup_amount(company_id, metric_id, year_id)


@_tool
def calculate_percentage_growth_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage growth from *old_value* to *new_value*.

    Args:
        new_value (float): More recent figure (numerator).
        old_value (float): Prior-period figure (denominator).

    Returns:
        float: Growth rate expressed as a percentage (e.g. ``0.6``).
    """
    return calculate_percentage_growth(new_value, old_value)


@_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage with a fixed number of decimals.

    Args:
        value (float): Numeric percentage (e.g. ``0.556``).
        decimals (int, optional): Digits after the decimal point. Defaults to 1.

    Returns:
        str: Human-readable string such as ``"0.6%"``.
    """
    return format_percentage(value, decimals)


@_tool
def get_random_financial_fact_tool() -> str:
    """Return a random, mostly irrelevant piece of financial trivia.

    Returns:
        str: A whimsical fact string (distractor).
    """
    return get_random_financial_fact()

###############################################################################
# Build the ToolCallingAgent instance
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Identifier of the chat model, e.g. ``gpt-3.5-turbo``.
        api_key (Optional[str]): API key for the provider or ``None``.
        api_base (Optional[str]): Custom endpoint URL or ``None`` for default.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools = [
        list_companies_tool,
        get_company_id_tool,
        list_metrics_tool,
        get_metric_id_tool,
        list_years_tool,
        get_year_id_tool,
        lookup_amount_tool,
        calculate_percentage_growth_tool,
        format_percentage_tool,
        get_random_financial_fact_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=20,  # include reasoning trace
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM agent on the given system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent ---------------------------------------------------
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs ---------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
