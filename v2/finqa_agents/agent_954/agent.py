import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers implemented in our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_cumulative_value,
    compute_growth_factor,
    compute_profit,
    round_to_nearest_thousand,
)

###############################################################################
#                        Thin wrappers exposed as tools                      #
###############################################################################


@make_tool
def get_cumulative_value_tool(company_name: str, date_text: str) -> Optional[float]:
    """Return the cumulative-return value for a company on a specific date.

    Args:
        company_name (str): Exact name of the company or index as stored in the
            database (case-sensitive).
        date_text (str): Date string in the same format used in the filings,
            for example ``"1/3/2009"``.

    Returns:
        float | None: The cumulative value (what a 100-dollar base investment
        became) or *None* if the pair is not present in the database.
    """
    return get_cumulative_value(company_name, date_text)


@make_tool
def compute_growth_factor_tool(start_cum: float, end_cum: float) -> float:
    """Compute the multiplicative growth factor between two cumulative values.

    Args:
        start_cum (float): Cumulative value at the start date (e.g. 100.0).
        end_cum (float): Cumulative value at the end date (e.g. 155.99).

    Returns:
        float: A factor such that ``start_cum * factor == end_cum``.
    """
    return compute_growth_factor(start_cum, end_cum)


@make_tool
def compute_profit_tool(initial_investment: float, growth_factor: float) -> float:
    """Convert an investment and growth factor into profit dollars.

    Args:
        initial_investment (float): Dollar amount originally invested (e.g.
            ``1_000_000`` for one million dollars).
        growth_factor (float): Multiplicative growth factor obtained from the
            cumulative-return data.

    Returns:
        float: Profit only – *final balance minus initial investment*.
    """
    return compute_profit(initial_investment, growth_factor)


@make_tool
def round_to_nearest_thousand_tool(value: float) -> int:
    """Round a monetary value to the nearest thousand dollars.

    Args:
        value (float): Any dollar amount, typically a profit figure.

    Returns:
        int: The value rounded to the nearest thousand (e.g. 559900 → 560000).
    """
    return round_to_nearest_thousand(value)


###############################################################################
#                               Agent factory                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to the finance tools."""

    tools = [
        get_cumulative_value_tool,
        compute_growth_factor_tool,
        compute_profit_tool,
        round_to_nearest_thousand_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )


###############################################################################
#                                 CLI entry-point                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt and persist output."""

    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed).")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":  # pragma: no cover
    main()
