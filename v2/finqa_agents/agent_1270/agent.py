import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

from smolagents import ToolCallingAgent, tool
from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_trust_fund_fair_value,
    get_trust_fund_deposits,
    calculate_trust_fund_difference,
    compute_percent_change,
    format_as_percent,
    list_all_companies,
    get_company_segment,
)

# ---------------------------------------------------------------------------
# Tool wrappers – every function must have a rich docstring so that the
# *smolagents* library can auto-generate JSON schemas for arguments & returns.
# ---------------------------------------------------------------------------


@tool
def get_trust_fund_fair_value_tool(company_name: str, year: int) -> float:  # noqa: D401
    """Return the fair value (USD millions) of a company’s decommissioning trust.

    Args:
        company_name: The full legal name of the company (case-insensitive),
            e.g. "entergy gulf states".
        year: Four-digit fiscal year, e.g. 2001 or 2002.

    Returns:
        The fair value (in USD *millions*) of the securities held in the
        decommissioning trust for *company_name* during *year*.
    """
    return get_trust_fund_fair_value(company_name, year)


@tool
def get_trust_fund_deposits_tool(company_name: str, year: int) -> float:  # noqa: D401
    """Return the deposits plus earnings (USD millions) held in a trust fund.

    Args:
        company_name: The full legal company name (case-insensitive).
        year: Four-digit fiscal year (e.g. 2001, 2002).

    Returns:
        Amount (USD *millions*) representing deposits **plus** accumulated
        earnings in the decommissioning trust for the specified company and
        year.
    """
    return get_trust_fund_deposits(company_name, year)


@tool
def calculate_trust_fund_difference_tool(fair_value: float, deposits: float) -> float:  # noqa: D401
    """Compute the unrealised gain / loss of a decommissioning trust.

    Args:
        fair_value: Fair value of the trust’s securities (USD millions).
        deposits: Deposits plus earnings held in the trust (USD millions).

    Returns:
        ``fair_value − deposits`` (USD millions). A positive number indicates
        an unrealised gain; a negative number indicates an unrealised loss.
    """
    return calculate_trust_fund_difference(fair_value, deposits)


@tool
def compute_percent_change_tool(previous_value: float, current_value: float) -> float:  # noqa: D401
    """Calculate the percentage change between two numeric values.

    Args:
        previous_value: Figure from the earlier period (numerator).
        current_value: Figure from the later period (denominator).

    Returns:
        Percentage change computed as ``(previous − current) / |current| × 100``.
    """
    return compute_percent_change(previous_value, current_value)


@tool
def format_as_percent_tool(value: float, rounding: int = 0) -> str:  # noqa: D401
    """Format a float as a human-readable percentage string.

    Args:
        value: Numeric value to be rendered as a percentage.
        rounding: Number of decimal places to preserve (default **0** for an
            integer percentage).

    Returns:
        A string such as "1221%" or "12.3%" depending on *rounding*.
    """
    return format_as_percent(value, rounding)


# ---------------------- supplementary / distraction tools ----------------------


@tool
def list_all_companies_tool() -> List[str]:  # noqa: D401
    """Return a list containing the names of **all** companies in the database."""
    return list_all_companies()


@tool
def get_company_segment_tool(company_name: str) -> str:  # noqa: D401
    """Return the business-segment classification for a company.

    Args:
        company_name: The full legal name of the company whose segment you
            wish to retrieve.

    Returns:
        A short text label (e.g. "domestic utility", "generation") describing
        the company’s primary business segment.
    """
    return get_company_segment(company_name)


# ---------------------------------------------------------------------------
# Helper for agent construction
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401
    """Create and configure a *ToolCallingAgent* bound to our tools."""

    registered_tools = [
        get_trust_fund_fair_value_tool,
        get_trust_fund_deposits_tool,
        calculate_trust_fund_difference_tool,
        compute_percent_change_tool,
        format_as_percent_tool,
        list_all_companies_tool,
        get_company_segment_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=registered_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist a verbose JSON trace (ensure serialisable)
    def _serialise(obj):
        try:
            json.dumps(obj)
            return obj
        except TypeError:
            return str(obj)

    verbose_payload = {
        "answer": final_answer,
        "messages": [_serialise(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
