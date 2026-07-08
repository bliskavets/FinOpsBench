import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# smolagents imports (LLM + agent wrapper)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment should have smolagents
    raise ImportError(
        "The 'smolagents' library must be installed. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – import our *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_metric_names,
    get_metric_id,
    list_calendar_years,
    get_year_id,
    get_financial_metric_value,
    calculate_percentage,
    format_percentage_to_whole_string,
    get_random_metric_value,  # decoy helper, still exposed
)

###############################################################################
# smolagents tool wrappers – EVERY docstring **must** describe parameters !!!!
###############################################################################


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return every company name stored in the synthetic finance database.

    Returns:
        A list of all company names (strings).
    """

    return list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a human-readable company name into its surrogate key.

    Args:
        company_name: Exact company name to look up.

    Returns:
        The integer *company_id* corresponding to ``company_name``.
    """

    return get_company_id(company_name)


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return every financial metric name present in the database.

    Returns:
        A list of metric names (strings).
    """

    return list_metric_names()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric name into its surrogate key.

    Args:
        metric_name: Financial metric name, e.g. "Total Operating Revenues".

    Returns:
        The integer *metric_id* representing ``metric_name``.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_calendar_years_tool() -> List[int]:
    """Return every calendar year for which data exists in the database.

    Returns:
        A list of four-digit years (integers).
    """

    return list_calendar_years()


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a four-digit calendar year into its surrogate key.

    Args:
        year: Four-digit calendar year (e.g. 2013).

    Returns:
        The integer *year_id* corresponding to ``year``.
    """

    return get_year_id(year)


@_make_tool
def get_financial_metric_value_tool(company_id: int, metric_id: int, year_id: int) -> int:
    """Return the numeric fact (in millions USD) for the provided dimension keys.

    Args:
        company_id: Surrogate key of the company.
        metric_id:  Surrogate key of the financial metric.
        year_id:    Surrogate key of the calendar year.

    Returns:
        The value (integer, millions of USD) stored in the *financials* table.
    """

    return get_financial_metric_value(company_id, metric_id, year_id)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator* expressed as a percentage.

    Args:
        numerator:   Numerator of the ratio.
        denominator: Denominator of the ratio; must be non-zero.

    Returns:
        The resulting percentage **without rounding** (e.g. 105.32).
    """

    return calculate_percentage(numerator, denominator)


@_make_tool
def format_percentage_to_whole_string_tool(value: float) -> str:
    """Round *value* to the nearest whole percent and append the '%' sign.

    Args:
        value: Percentage value as a float (e.g. 104.6).

    Returns:
        Human-friendly percentage string, e.g. "105%".
    """

    return format_percentage_to_whole_string(value)


###############################################################################
# Optional / distraction helper – not required for the optimal reasoning path
###############################################################################


@_make_tool
def get_random_metric_value_tool(company_name: str, year: int) -> Tuple[str, int]:
    """Return a *random* (metric_name, value) pair for the given company & year.

    Args:
        company_name: Company for which to fetch a random metric.
        year:         Calendar year.

    Returns:
        Tuple of ``(metric_name, value_mil)``.  Provided solely as a decoy.
    """

    return get_random_metric_value(company_name, year)


# ---------------------------------------------------------------------------
# Utility to build the agent with our toolset
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all declared tools.

    Args:
        model_name: Underlying chat-model identifier (e.g. "gpt-3.5-turbo").
        api_key:    API key for the provider (if required).
        api_base:   Alternative base URL (for Azure / proxy setups).

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        list_company_names_tool,
        get_company_id_tool,
        list_metric_names_tool,
        get_metric_id_tool,
        list_calendar_years_tool,
        get_year_id_tool,
        get_financial_metric_value_tool,
        calculate_percentage_tool,
        format_percentage_to_whole_string_tool,
        get_random_metric_value_tool,  # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI function
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent on a prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Plain-text file where the agent's answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var override if None)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (e.g., for Azure OpenAI)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ---------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent ----------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent ------------------------------------------------------------
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs ------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Save *all* messages / tool calls for debugging
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
