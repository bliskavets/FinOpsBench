import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation infra provides the pkg
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool implementations (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_risk_categories as _list_risk_categories_impl,
    get_global_var_for_category_and_year as _get_global_var_for_category_and_year_impl,
    get_all_global_var_for_category as _get_all_global_var_for_category_impl,
    get_regional_breakdown as _get_regional_breakdown_impl,
    get_random_desk_var_sample as _get_random_desk_var_sample_impl,
    compute_percentage_change as _compute_percentage_change_impl,
)

###############################################################################
#                                TOOL WRAPPERS                               #
###############################################################################
# NOTE: smolagents automatically derives a JSON schema from the docstring.    #
# The docstring therefore **must** contain an "Args:" block with every        #
# parameter described; otherwise schema generation fails.                      #
###############################################################################


@_tool
def list_risk_categories() -> List[str]:
    """Return every risk-category name present in the database.

    Returns:
        List[str]: Alphabetically-sorted list of risk-category names (e.g. "interest rates").
    """
    return _list_risk_categories_impl()


@_tool
def get_global_var_for_category_and_year(category: str, year: int) -> float:
    """Fetch the firm-wide Average Daily VaR (USD millions) for a category/year.

    Args:
        category (str): Name of the risk category (case-insensitive), e.g. "interest rates".
        year (int): Fiscal year (four-digit), e.g. 2017.

    Returns:
        float: Average Daily VaR expressed in millions of USD for the specified inputs.
    """
    return _get_global_var_for_category_and_year_impl(category, year)


@_tool
def get_all_global_var_for_category(category: str) -> Dict[int, float]:
    """Return a mapping {year → Average Daily VaR} for a single risk category.

    Args:
        category (str): Risk-category name (case-insensitive).

    Returns:
        Dict[int, float]: Dictionary whose keys are fiscal years and values are VaR figures.
    """
    return _get_all_global_var_for_category_impl(category)


@_tool
def get_regional_breakdown(category: str, year: int) -> Dict[str, float]:
    """Provide regional Average Daily VaR numbers for a category/year pair.

    Args:
        category (str): The risk-category name.
        year (int): Fiscal year of interest.

    Returns:
        Dict[str, float]: Mapping {region_code → Average Daily VaR (USD millions)}.
    """
    return _get_regional_breakdown_impl(category, year)


@_tool
def get_random_desk_var_sample(category: str, year: int, n: int = 5) -> List[float]:
    """Return *n* random desk-level daily VaR observations (decoy helper).

    Args:
        category (str): Risk-category name.
        year (int): Fiscal year.
        n (int, optional): Number of random observations to return (default 5).

    Returns:
        List[float]: List of *n* VaR numbers (USD millions) sampled from desk-level data.
    """
    return _get_random_desk_var_sample_impl(category, year, n)


@_tool
def compute_percentage_change(old: float, new: float) -> str:
    """Compute `(new − old) / old × 100` and format as a whole-number percent.

    Args:
        old (float): Baseline value.
        new (float): New value to compare against the baseline.

    Returns:
        str: Percentage change rounded to the nearest integer and suffixed with '%', e.g. "-11%".
    """
    return _compute_percentage_change_impl(old, new)


###############################################################################
#                          AGENT CONSTRUCTION FUNCTION                        #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a **ToolCallingAgent** wired to the six wrappers above.

    Args:
        model_name (str, optional): OpenAI chat-model name. Defaults to "gpt-3.5-turbo-0613".
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Alternative base URL for the OpenAI API (e.g., Azure).

    Returns:
        ToolCallingAgent: Configured agent instance ready for `.run()`.
    """

    tools = [
        list_risk_categories,
        get_global_var_for_category_and_year,
        get_all_global_var_for_category,
        get_regional_breakdown,
        get_random_desk_var_sample,
        compute_percentage_change,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,  # provide ample thinking steps without overkill
        return_full_result=True,
    )


###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point: run the agent with a system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the VaR Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
