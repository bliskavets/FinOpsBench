import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    get_company_id_by_alias,
    list_metric_types_for_company,
    get_metric_value,
    calculate_percentage_growth,
    list_companies_by_sector,  # distractor – intentionally exposed
)

###############################################################################
# 1. Wrap each primitive with the @tool decorator so the LLM can call them    #
###############################################################################

@_make_tool
def get_company_id_by_name_tool(name: str) -> Optional[int]:
    """Return the internal numeric identifier of a company.

    Args:
        name: The full *legal* company name to search for (case-insensitive).

    Returns:
        The company_id if an exact match is found, otherwise **None**.
    """
    return get_company_id_by_name(name)


@_make_tool
def get_company_id_by_alias_tool(alias: str) -> Optional[int]:
    """Return the internal numeric identifier of a company by its alias.

    Args:
        alias: A known alias or shortened name of the company (case-insensitive).

    Returns:
        The company_id linked to the alias, or **None** when the alias is
        unknown.
    """
    return get_company_id_by_alias(alias)


@_make_tool
def list_metric_types_for_company_tool(company_id: int) -> List[str]:
    """List all metric types available for a given company.

    Args:
        company_id: Numeric identifier as returned by the identification tools.

    Returns:
        A list of metric type strings (e.g. ``["stock_index", "revenue"]``).
    """
    return list_metric_types_for_company(company_id)


@_make_tool
def get_metric_value_tool(company_id: int, year: int, metric_type: str = "stock_index") -> Optional[float]:
    """Retrieve the numeric value of a metric for a specific company & year.

    Args:
        company_id: Internal numeric identifier of the company.
        year: Calendar year of interest (e.g. 2014).
        metric_type: The metric to retrieve (defaults to ``"stock_index"``).

    Returns:
        The metric value as a float or **None** if the record does not exist.
    """
    return get_metric_value(company_id, year, metric_type)


@_make_tool
def calculate_percentage_growth_tool(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute percentage growth from *old_value* to *new_value*.

    Args:
        old_value: The starting numeric value.
        new_value: The ending numeric value.
        decimals: Number of decimal places to keep in the formatted output.

    Returns:
        A percentage string formatted with a trailing percent sign, e.g.
        ``"11.8%"``.
    """
    return calculate_percentage_growth(old_value, new_value, decimals)


@_make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:
    """Return company names belonging to the specified sector (distractor).

    Args:
        sector: Sector name, case-insensitive (e.g. ``"Technology"``).

    Returns:
        A list of company legal names in that sector. This tool is *not*
        required for solving the main task and exists purely as noise.
    """
    return list_companies_by_sector(sector)

#######################################################################
# 2. Helper : build a ToolCallingAgent wired to the wrapped functions  #
#######################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent instance."""

    tools = [
        get_company_id_by_name_tool,
        get_company_id_by_alias_tool,
        list_metric_types_for_company_tool,
        get_metric_value_tool,
        calculate_percentage_growth_tool,
        list_companies_by_sector_tool,  # extra / distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous cap
        verbosity_level=0,     # suppress stdout noise; steps are captured later
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# 3. CLI entry-point                                                         #
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent with the supplied system prompt and store outputs."""

    parser = argparse.ArgumentParser(
        description="Execute the financial QA agent over the synthetic environment."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool calls.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required).")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional override).")

    args = parser.parse_args()

    # 1️⃣  Read system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate agent and run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # *result* is a ToolResult; its ``output`` attribute holds the model's answer.
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Convert messages to strings to guarantee JSON serialisability
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()