import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – available in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset for this environment)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after try/except for clarity
    list_all_companies,
    list_all_metric_aliases,
    resolve_metric_alias,
    get_metric_value,
    calculate_percentage_change,
    format_percentage,
    get_random_financial_quote,
)

###############################################################################
# Wrap each python helper with `@make_tool` so *smolagents* can call it        #
###############################################################################


@make_tool
def list_all_companies_tool() -> List[str]:
    """Return all company names stored in the synthetic database.

    Returns:
        List[str]: Alphabetically sorted list of company names.
    """

    return list_all_companies()


@make_tool
def list_all_metric_aliases_tool() -> List[str]:
    """Return every metric alias recorded in the database.

    Returns:
        List[str]: Human-readable aliases that map to canonical metric names.
    """

    return list_all_metric_aliases()


@make_tool
def resolve_metric_alias_tool(alias: str) -> str:
    """Resolve an *alias* to the canonical metric name recognised by the DB.

    Args:
        alias (str): Human-readable alias, e.g. "weighted average shares outstanding for diluted net earnings per share".

    Returns:
        str: Canonical metric name, e.g. ``weighted_avg_shares_diluted``.
    """

    return resolve_metric_alias(alias)


@make_tool
def get_metric_value_tool(metric_name_or_alias: str, year: int, company_name: Optional[str] = None) -> float:
    """Fetch the numeric value for (*metric*, *year*, *company*).

    Args:
        metric_name_or_alias (str): Canonical metric name **or** any known alias.
        year (int): Four-digit fiscal year (e.g. 2008).
        company_name (str, optional): Company to query. If *None*, the default company is used.

    Returns:
        float: Requested numeric value.
    """

    return get_metric_value(metric_name_or_alias, year, company_name)


@make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* → *new_value*.

    Args:
        old_value (float): Starting value.
        new_value (float): Ending value.

    Returns:
        float: Percentage change (positive for increase, negative for decrease).
    """

    return calculate_percentage_change(old_value, new_value)


@make_tool
def format_percentage_tool(value: float, round_to: int = 0) -> str:
    """Format *value* as a percentage string with the requested precision.

    Args:
        value (float): Raw percentage value (e.g. -4.123).
        round_to (int, optional): Number of decimal places to round before formatting. Defaults to 0.

    Returns:
        str: Formatted percentage including the sign and "%" symbol.
    """

    return format_percentage(value, round_to)


# Optional distraction tool – not required for the optimal reasoning path
@make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random finance-related aphorism.

    Returns:
        str: A random quote (irrelevant to the task but available).
    """

    return get_random_financial_quote()


###############################################################################
# Helper that creates a configured *smolagents* ToolCallingAgent              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to the domain tools.

    Args:
        model_name (str, optional): Chat-model identifier. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (str, optional): API key for the chosen LLM backend.
        api_base (str, optional): Alternative base URL for the LLM backend.

    Returns:
        ToolCallingAgent: Configured agent instance ready for ``.run()``.
    """

    tool_objects: List[Tool] = [
        list_all_companies_tool,
        list_all_metric_aliases_tool,
        resolve_metric_alias_tool,
        get_metric_value_tool,
        calculate_percentage_change_tool,
        format_percentage_tool,
        get_random_financial_quote_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,
        verbosity_level=20,  # increased verbosity helps debugging during evaluation
        return_full_result=True,
    )


###############################################################################
# CLI wrapper                                                                 #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(
        description="Run the financial QA agent with tool-calling abilities."
    )
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the system-prompt text file",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the agent's final answer will be written",
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the full agent conversation & tool calls",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat model name passed to smolagents",
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument(
        "--api_base", default=None, help="Alternate API base URL (optional)"
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )
    agent_result: Any = agent.run(system_prompt)

    # 3️⃣  Extract final answer (``ToolCallingAgent`` exposes `.output`)
    final_answer: str = str(getattr(agent_result, "output", agent_result)).strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "raw_result": str(agent_result),
    }
    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
