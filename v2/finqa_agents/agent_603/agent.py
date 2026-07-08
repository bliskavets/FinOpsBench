import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – the evaluation environment is expected to provide the
# ``smolagents`` package.  We fail with a clear error message otherwise.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – environment should have it
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n"
        "`pip install smolagents` before executing this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in *tools_augmented.py*).
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    get_calendar_year_for_fiscal,
    get_company_cumulative_return,
    get_index_cumulative_return,
    list_all_company_names,
    list_available_calendar_years,
)

# ---------------------------------------------------------------------------
# Wrap each helper in a @tool decorator so the LLM can call it by *name*.
# IMPORTANT: the docstring of every wrapper *must* list **all** parameters –
# otherwise smolagents cannot build a JSON schema for tool calling.
# ---------------------------------------------------------------------------


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> int:  # noqa: D401
    """Return the internal numeric *company_id*.

    Args:
        company_name: The exact or case-insensitive company name (e.g., "Snap-on Incorporated").

    Returns:
        The database's integer ``company_id`` corresponding to *company_name*.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def get_calendar_year_for_fiscal_tool(fiscal_year: int) -> int:  # noqa: D401
    """Translate a fiscal year into a calendar year.

    Args:
        fiscal_year: The fiscal year (e.g., 2015) to translate.

    Returns:
        The calendar year that stores the cumulative-return row for *fiscal_year*.
    """

    return get_calendar_year_for_fiscal(fiscal_year)


@_make_tool
def get_company_cumulative_return_tool(company_id: int, calendar_year: int) -> float:  # noqa: D401,E501
    """Return a company's cumulative total shareholder return for one year.

    Args:
        company_id: The integer primary key of the company.
        calendar_year: The calendar year whose data we want.

    Returns:
        The cumulative return (float) for *company_id* in *calendar_year*.
    """

    return get_company_cumulative_return(company_id, calendar_year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – exposed to the agent but **not needed**
# for the optimal solution.  Still, they must have proper docstrings.
# ---------------------------------------------------------------------------


@_make_tool
def get_index_cumulative_return_tool(index_name: str, calendar_year: int) -> float:  # noqa: D401,E501
    """Return the cumulative return for a stock-market index.

    Args:
        index_name: Human-readable index name (e.g., "S&P 500").
        calendar_year: Calendar year for which to retrieve the value.

    Returns:
        The cumulative return of *index_name* in *calendar_year*.
    """

    return get_index_cumulative_return(index_name, calendar_year)


@_make_tool
def list_all_company_names_tool() -> List[str]:  # noqa: D401
    """List every company name present in the database.

    Returns:
        A list of company names (strings) sorted alphabetically.
    """

    return list_all_company_names()


@_make_tool
def list_available_calendar_years_tool() -> List[int]:  # noqa: D401
    """Return the calendar years for which the database contains *any* data.

    Returns:
        A sorted list of integer calendar years.
    """

    return list_available_calendar_years()


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent wired up with all tools and an LLM.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent instance.

    Args:
        model_name: Identifier of the chat model to use (default: GPT-3.5-Turbo).
        api_key: Optional API key for the model provider.
        api_base: Optional custom API base URL.

    Returns:
        A ready-to-run ToolCallingAgent.
    """

    tool_objects = [
        get_company_id_by_name_tool,
        get_calendar_year_for_fiscal_tool,
        get_company_cumulative_return_tool,
        get_index_cumulative_return_tool,
        list_all_company_names_tool,
        list_available_calendar_years_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,  # generous upper bound – optimal solution needs < 5
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point so that the file is executable as a script.
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood is fine here.
    """Run the LLM agent on the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the Snap-on QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent run (reasoning + tool calls)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to employ")
    parser.add_argument("--api_key", default=None, help="API key for the chat-model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt given by the environment.
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent and execute it.
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # ``run_result.output`` holds the final textual reply from the agent.
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs so that the evaluation harness can inspect them.
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": run_result.output,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m)  # type: ignore[attr-defined]
            for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
