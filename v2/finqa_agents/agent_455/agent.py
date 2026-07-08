import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_executives_with_salary_for_year,
    get_base_salary_for_executive_and_year,
    get_top_n_salaries_for_year,
    get_highest_salary_for_year,
    get_second_highest_salary_for_year,
    list_all_executives,
    get_highest_salary_overall,
    get_average_salary_for_year,
)

###############################################################################
# 1.  Wrap raw functions as *smolagents* tools                                #
###############################################################################
# IMPORTANT: smolagents’ introspection layer requires Google-style ("Args:")
#            or Sphinx (":param …:") docstrings that explicitly document *all*
#            parameters.  The previous version used Numpy-style which caused a
#            DocstringParsingException.  We therefore switch to Google-style
#            throughout.
###############################################################################


@make_tool
def list_executives_with_salary_for_year_tool(year: int) -> List[str]:
    """Return every executive that has a salary record in *year*.

    Args:
        year (int): Fiscal year to filter by (e.g., 2017).

    Returns:
        List[str]: Alphabetically-sorted list of executive names.
    """

    return list_executives_with_salary_for_year(year)


@make_tool
def get_base_salary_for_executive_and_year_tool(name: str, year: int) -> int:
    """Return the exact base salary (USD) for *name* in *year*.

    Args:
        name (str): Full name of the executive as stored in the database.
        year (int): Fiscal year of interest (e.g., 2017).

    Returns:
        int: Base-salary amount in whole US dollars.
    """

    return get_base_salary_for_executive_and_year(name, year)


@make_tool
def get_top_n_salaries_for_year_tool(year: int, n: int) -> List[int]:
    """Return the *n* highest salaries for the chosen year.

    Args:
        year (int): Fiscal year (e.g., 2017).
        n (int): How many top salaries to return (must be positive).

    Returns:
        List[int]: Salaries in descending order.
    """

    return get_top_n_salaries_for_year(year, n)


@make_tool
def get_highest_salary_for_year_tool(year: int) -> int:
    """Return the single highest salary for *year*.

    Args:
        year (int): Fiscal year (e.g., 2017).

    Returns:
        int: Highest salary (USD).
    """

    return get_highest_salary_for_year(year)


@make_tool
def get_second_highest_salary_for_year_tool(year: int) -> int:
    """Return the second-highest salary for *year*.

    Args:
        year (int): Fiscal year (e.g., 2017).

    Returns:
        int: Second-highest salary (USD).
    """

    return get_second_highest_salary_for_year(year)

###############################################################################
# 2.  Supplementary / distractor tools                                       #
###############################################################################


@make_tool
def list_all_executives_tool() -> List[str]:
    """Return every executive name in the entire database (all years).

    Returns:
        List[str]: Alphabetically-sorted executive names.
    """

    return list_all_executives()


@make_tool
def get_highest_salary_overall_tool() -> int:
    """Return the highest salary in the database, disregarding fiscal years.

    Returns:
        int: Maximum salary (USD).
    """

    return get_highest_salary_overall()


@make_tool
def get_average_salary_for_year_tool(year: int) -> float:
    """Return the average salary for *year* — mostly a distractor.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Arithmetic mean salary (USD).
    """

    return get_average_salary_for_year(year)

###############################################################################
# 3.  Build the ToolCallingAgent                                             #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a ToolCallingAgent wired to our salary-query tools.

    Args:
        model_name (str): HuggingFace / OpenAI chat-model ID.
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Base URL for the model provider.

    Returns:
        ToolCallingAgent: Configured agent ready for execution.
    """

    tool_objects = [
        # Core tools
        list_executives_with_salary_for_year_tool,
        get_base_salary_for_executive_and_year_tool,
        get_top_n_salaries_for_year_tool,
        get_highest_salary_for_year_tool,
        get_second_highest_salary_for_year_tool,
        # Distractors
        list_all_executives_tool,
        get_highest_salary_overall_tool,
        get_average_salary_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# 4.  CLI entry-point                                                        #
###############################################################################

def main() -> None:
    """Run the LLM agent and write both the answer and a verbose log to disk."""

    parser = argparse.ArgumentParser(description="Run the salary-gap QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Destination file for the agent’s final answer")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file to store the agent’s reasoning steps & tool calls"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise a lightweight version of the verbose payload that is JSON-safe
    verbose_payload: Dict[str, Any] = {
        "output": run_result.output,
        "messages": [
            m.__dict__ if hasattr(m, "__dict__") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()