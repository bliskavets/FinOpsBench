import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment provides it
    raise ImportError(
        "The 'smolagents' package is required for this script.\n"
        "Install with: pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Finance-domain helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – import after smolagents is OK
    list_companies,
    get_company_id,
    list_company_securities,
    list_securities_by_category,
    get_security_fair_value,
    get_company_yearly_fair_value_sum,
    calculate_percent_change,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Wrap each helper as a smolagents Tool (all functions MUST have return type hints)
# ---------------------------------------------------------------------------


@make_tool
def list_companies_tool() -> List[str]:
    """Return **all** company names present in the finance database.

    Returns:
        list[str]: Every distinct company name ordered alphabetically.
    """

    return list_companies()


@make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a *company name* to its internal numeric identifier.

    Args:
        company_name: The exact company name as stored in the database.
    Returns:
        int: The unique `company_id` that represents the company.
    """

    return get_company_id(company_name)


@make_tool
def list_company_securities_tool(
    company_id: int,
    category: Optional[str] = None,
    reporting_level: Optional[int] = None,
) -> List[Tuple[int, str, str, int]]:
    """Return securities that belong to a company, with optional filters.

    Args:
        company_id: Numeric identifier for the company (see
            ``get_company_id_tool``).
        category: Restrict the results to a specific security *category*
            such as ``"ARS"`` or ``"Municipal Bonds"``.
        reporting_level: Filter by fair-value hierarchy level (1, 2 or 3).

    Returns:
        list[tuple]: Each tuple holds ``(security_id, name, category, reporting_level)``.
    """

    return list_company_securities(
        company_id, category=category, reporting_level=reporting_level
    )


@make_tool
def list_securities_by_category_tool(category: str) -> List[Tuple[int, str, int]]:
    """Return **all** securities (across companies) that fit a *category*.

    Args:
        category: Security category label, e.g. ``"ARS"``.

    Returns:
        list[tuple]: Tuples of ``(security_id, name, reporting_level)``.
    """

    return list_securities_by_category(category)


@make_tool
def get_security_fair_value_tool(security_id: int, year: int) -> float:
    """Return the year-end *fair value* (in millions USD) for a security.

    Args:
        security_id: Identifier of the security (obtained from one of the
            *list* tools).
        year: Calendar year, e.g. ``2008``.

    Returns:
        float: Fair value in millions of USD.
    """

    return get_security_fair_value(security_id, year)


@make_tool
def get_company_yearly_fair_value_sum_tool(
    company_id: int,
    year: int,
    reporting_level: Optional[int] = None,
) -> float:
    """Aggregate fair value across **all** securities of a company for a year.

    Args:
        company_id: Numeric company identifier.
        year: Calendar year of interest.
        reporting_level: If provided, limit aggregation to the selected
            fair-value hierarchy level (1, 2, or 3).

    Returns:
        float: Aggregated fair value (millions USD).
    """

    return get_company_yearly_fair_value_sum(
        company_id, year, reporting_level=reporting_level
    )


@make_tool
def calculate_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute the signed percent change between two numeric values.

    Args:
        old_value: Initial value (denominator).
        new_value: Ending value (numerator).

    Returns:
        float: Percent change expressed as a signed percentage (e.g. ``-6.25``).
    """

    return calculate_percent_change(old_value, new_value)


@make_tool
def format_percentage_tool(value: float, digits: int = 2) -> str:
    """Format a numeric percentage into a human-readable string.

    Args:
        value: Numeric percent value (e.g. ``-6.25``).
        digits: Number of decimal digits to include. Defaults to 2.

    Returns:
        str: Percentage string like ``"-6.25%"``.
    """

    return format_percentage(value, digits=digits)


# List of all tool objects to expose to the agent
TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    list_company_securities_tool,
    list_securities_by_category_tool,
    get_security_fair_value_tool,
    get_company_yearly_fair_value_sum_tool,
    calculate_percent_change_tool,
    format_percentage_tool,
]

# ---------------------------------------------------------------------------
# Helper: build a ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to the finance-domain tools.

    Args:
        model_name: Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider.
        api_base: Alternate API base URL, if needed.

    Returns:
        ToolCallingAgent: Configured agent ready to execute against a system
        prompt.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,  # reasonable upper bound
        verbosity_level=0,  # suppress internal chatter
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist its outputs."""

    parser = argparse.ArgumentParser(
        description="Execute the financial-analysis agent with tool access."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env override)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = result.output.strip()
    Path(args.output).write_text(final_answer)

    # Store verbose trace for later inspection
    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
