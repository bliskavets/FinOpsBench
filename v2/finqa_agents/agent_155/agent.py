import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# Third-party: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – the evaluation env provides it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_period_id,
    get_average_price_by_period_id,
    get_average_price,
    calculate_percentage_change,
    list_periods_for_year,
    get_remaining_buyback_budget,
    get_month_number,
)

###############################################################################
# Helper ➜ Wrap each domain function in a smolagents "tool" with a COMPLETE
# docstring – every parameter must be documented, otherwise smolagents raises
# DocstringParsingException.  We use Google-style docstrings throughout.
###############################################################################

@_make_tool
def find_period_id_tool(period_text: str) -> Optional[int]:
    """Return the numeric identifier for a textual period label.

    Args:
        period_text: The period label exactly as it appears in the filing, e.g.
            "october 1-31 2009".  Lookup is case-insensitive.

    Returns:
        An integer primary-key ID if the period exists, otherwise ``None``.
    """
    return find_period_id(period_text)


@_make_tool
def get_average_price_by_period_id_tool(period_id: int) -> Optional[float]:
    """Fetch the average share-repurchase price for a given *period_id*.

    Args:
        period_id: The internal numeric identifier that refers to a row in the
            ``periods`` table of the synthetic database.

    Returns:
        The average price paid per share (float).  If the filing did not
        disclose a value for that period the function returns ``None``.
    """
    return get_average_price_by_period_id(period_id)


@_make_tool
def get_average_price_tool(period_text: str) -> Optional[float]:
    """Convenience wrapper that maps *period_text* directly to the average price.

    Args:
        period_text: Human-readable period label, e.g. "december 1-31 2009".

    Returns:
        The average price (float) or ``None`` if unavailable.
    """
    return get_average_price(period_text)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float, decimals: int = 1) -> float:
    """Calculate the percentage change from *start_value* to *end_value*.

    Args:
        start_value: The baseline value.
        end_value:   The comparison value.
        decimals:    Number of decimal places to round the result to.

    Returns:
        The percentage change, rounded as requested.
    """
    return calculate_percentage_change(start_value, end_value, decimals=decimals)


# ---------------------------------------------------------------------------
# Optional / distraction helpers – included to increase search space.
# ---------------------------------------------------------------------------

@_make_tool
def list_periods_for_year_tool(year: int) -> List[str]:
    """List all textual period labels belonging to *year*.

    Args:
        year: Four-digit calendar year (e.g., 2009).

    Returns:
        A list of period labels sorted chronologically.
    """
    return list_periods_for_year(year)


@_make_tool
def get_remaining_buyback_budget_tool(period_text: str) -> Optional[float]:
    """Return remaining buy-back authorisation at the end of *period_text*.

    Args:
        period_text: Period label, case-insensitive.

    Returns:
        Remaining dollar authorisation (float) or ``None`` if unavailable.
    """
    return get_remaining_buyback_budget(period_text)


@_make_tool
def get_month_number_tool(period_text: str) -> Optional[int]:
    """Extract the calendar month (1-12) from *period_text*.

    Args:
        period_text: The textual period label.

    Returns:
        Integer month number (1-12) or ``None`` if the period is unknown.
    """
    return get_month_number(period_text)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate the LLM-powered agent with all declared tools.

    Args:
        model_name: Name of the OpenAI chat model.
        api_key:    API key for the OpenAI service (can be provided via env).
        api_base:   Optional custom base URL (e.g. Azure OpenAI endpoint).

    Returns:
        A configured ``ToolCallingAgent`` instance ready to run.
    """

    tool_objects = [
        find_period_id_tool,
        get_average_price_by_period_id_tool,
        get_average_price_tool,
        calculate_percentage_change_tool,
        # noise helpers
        list_periods_for_year_tool,
        get_remaining_buyback_budget_tool,
        get_month_number_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,          # ample for this micro-task
        verbosity_level=20,    # keep traces for debugging purposes
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – executes the agent and stores outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt file and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the share-price growth QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file that will contain the agent's full run result")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (fallbacks to env var if omitted)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist results – final answer (plain) and verbose JSON artefact
    final_answer: str = run_result.output.strip()
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, str] = {
        "output": run_result.output,
        "messages": str(run_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
