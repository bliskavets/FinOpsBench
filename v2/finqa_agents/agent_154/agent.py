import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    fetch_company_id,
    list_fiscal_years,
    fetch_year_id,
    fetch_option_pricing,
    compute_percent_change,
    list_annotations,
    compute_company_average,
)

# ---------------------------------------------------------------------------
# Wrap every domain function with @tool so the LLM can invoke them -------------
# Each wrapper MUST have a fully-specified Google-style docstring so that
# smolagents can generate a JSON schema for argument validation.
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """List all company names.

    Returns:
        List[str]: Alphabetically sorted list of every company name that
        appears in the underlying database.
    """
    return list_companies()


@_make_tool
def fetch_company_id_tool(company_name: str) -> int:
    """Look up the internal identifier for a company.

    Args:
        company_name (str): Exact name of the company as stored in the DB
            (e.g. ``"Visa Inc."``).

    Returns:
        int: The surrogate primary-key for the given company.
    """
    return fetch_company_id(company_name)


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """List all fiscal years present in the database.

    Returns:
        List[int]: Sorted list of every fiscal year for which *any* metric
        data exists.
    """
    return list_fiscal_years()


@_make_tool
def fetch_year_id_tool(fiscal_year: int) -> int:
    """Look up the internal identifier for a fiscal year.

    Args:
        fiscal_year (int): Calendar year of interest (e.g. ``2015``).

    Returns:
        int: The surrogate primary-key corresponding to ``fiscal_year``.
    """
    return fetch_year_id(fiscal_year)


@_make_tool
def fetch_option_pricing_tool(company_id: int, year_id: int) -> float:
    """Retrieve the fair-value-per-option figure for a company–year pair.

    Args:
        company_id (int): Internal company identifier (see
            :func:`fetch_company_id_tool`).
        year_id (int): Internal fiscal-year identifier (see
            :func:`fetch_year_id_tool`).

    Returns:
        float: Fair value per option granted (USD).
    """
    return fetch_option_pricing(company_id, year_id)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Calculate the percent change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline numeric value.
        new_value (float): New numeric value to compare against the baseline.

    Returns:
        float: Percent change expressed as a raw float (e.g. ``24.7`` for
        a 24.7 % increase).
    """
    return compute_percent_change(old_value, new_value)


# ------------------------- auxiliary / distractor tools ------------------------


@_make_tool
def list_annotations_tool(company_name: str, fiscal_year: int) -> List[str]:
    """Return any textual annotations stored for a company & fiscal year.

    Args:
        company_name (str): Exact company name.
        fiscal_year (int): Fiscal year (e.g. ``2016``).

    Returns:
        List[str]: Zero or more annotation strings.
    """
    return list_annotations(company_name, fiscal_year)


@_make_tool
def compute_company_average_tool(company_name: str, start_year: int, end_year: int) -> float:
    """Average fair-value-per-option over an interval.

    Args:
        company_name (str): Target company name.
        start_year (int): Inclusive start of the fiscal-year window.
        end_year (int): Inclusive end of the fiscal-year window.

    Returns:
        float: The average fair value per option for the specified window.
    """
    return compute_company_average(company_name, start_year, end_year)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent -----------------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a :class:`~smolagents.ToolCallingAgent`."""

    tool_objects = [
        list_companies_tool,
        fetch_company_id_tool,
        list_fiscal_years_tool,
        fetch_year_id_tool,
        fetch_option_pricing_tool,
        compute_percent_change_tool,
        list_annotations_tool,
        compute_company_average_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,            # generous allowance
        return_full_result=True, # so we can inspect messages later on
        verbosity_level=20,      # emits tool-call info (debug-friendly)
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point ---------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM-powered agent and persist its response."""

    parser = argparse.ArgumentParser(
        description="Execute the financial-analysis agent on a given system prompt."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (plain text)")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Where to write the agent's reasoning / tool history (JSON)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required by the backend)")
    parser.add_argument("--api_base", default=None, help="Optional non-default OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and run it
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    # Store the entire messages / reasoning chain for later debugging
    verbose_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
