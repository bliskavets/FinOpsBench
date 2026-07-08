import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
#  Third-party dependency – smolagents. Fail fast if it is missing so that the
#  user immediately knows what to install.                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in eval infra
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
#  Finance-domain back-end functions (implemented in tools_augmented.py)      
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_countries_with_data_for_year,
    get_cross_border_amount,
    get_kpi_value,
    compute_total_consolidated_assets,
    list_available_years,
    get_tier1_ratio,
)

###############################################################################
#  Wrap each Python function so that smolagents can expose it as a *tool*     #
#  to the language-model.  The decorator reads the docstring to auto-create   #
#  the JSON schema that the LLM needs.                                        #
###############################################################################

@_make_tool
def get_countries_with_data_for_year_tool(year: int) -> List[str]:
    """Return all country names that have cross-border data for *year*.

    Args:
        year (int): Fiscal year, e.g. ``2006``.

    Returns:
        List[str]: Alphabetically-sorted list of lowercase country names.
    """
    return get_countries_with_data_for_year(year)


@_make_tool
def get_cross_border_amount_tool(country: str, year: int) -> float:
    """Return the cross-border outstanding amount for a *country* & *year*.

    Args:
        country (str): Country name (case-insensitive).
        year (int): Fiscal year, e.g. ``2006``.

    Returns:
        float: Amount in *millions* of USD.
    """
    return get_cross_border_amount(country, year)


@_make_tool
def get_kpi_value_tool(year: int, category: str, name: str) -> float:
    """Retrieve a numeric KPI from the finance database.

    Args:
        year (int): Fiscal year.
        category (str): KPI category, e.g. ``"cross_border"``.
        name (str): KPI name inside the category, e.g. ``"pct_of_total_assets"``.

    Returns:
        float: KPI value.
    """
    return get_kpi_value(year, category, name)


@_make_tool
def compute_total_consolidated_assets_tool(cross_border_millions: float, percentage_of_total: float) -> float:
    """Compute total consolidated assets given cross-border amount & share.

    Args:
        cross_border_millions (float): Cross-border outstandings in millions.
        percentage_of_total (float): Share of total assets in percent.

    Returns:
        float: Total consolidated assets (same units as the input amount).
    """
    return compute_total_consolidated_assets(cross_border_millions, percentage_of_total)


# --------------------  supplementary / distraction tools  -------------------

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the finance database."""
    return list_available_years()


@_make_tool
def get_tier1_ratio_tool(year: int) -> float:
    """Return the Tier-1 capital ratio for the specified *year*.

    Args:
        year (int): Fiscal year for which to obtain the Tier-1 ratio.

    Returns:
        float: Tier-1 capital ratio expressed as a percentage.
    """
    return get_tier1_ratio(year)


# ---------------------------------------------------------------------------
#  Helper – assemble a ToolCallingAgent wired with our tools.                
# ---------------------------------------------------------------------------

def build_agent(*, model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* ready for inference."""

    tools = [
        get_countries_with_data_for_year_tool,
        get_cross_border_amount_tool,
        get_kpi_value_tool,
        compute_total_consolidated_assets_tool,
        list_available_years_tool,  # decoy
        get_tier1_ratio_tool,       # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,        # sufficient for multi-hop reasoning
        verbosity_level=20,  # capture chain-of-thought & tool calls
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#  CLI entry-point – required by the task specification                       
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the finance QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model ID")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist a *JSON-serialisable* verbose trace for debugging
    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()