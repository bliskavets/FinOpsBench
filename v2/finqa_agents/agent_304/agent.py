import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the eval environment provides it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_cost_types_for_report,
    get_unrecognized_cost,
    normalise_amount_to_billions,
    get_recognition_period,
    compute_annualised_cost,
    aggregate_unrecognized_cost_by_year,
)

###############################################################################
#                           Tool wrappers for LLM                            #
###############################################################################
# NOTE:  *smolagents* inspects the docstring to build a JSON schema, so every
#        argument **must** be documented under an "Args:" section.


@make_tool
def list_cost_types_for_report_tool(report_date: str) -> List[str]:
    """Return all compensation-cost categories that appear in a report.

    Args:
        report_date: Calendar date in the form ``YYYY-MM-DD`` (e.g. ``"2009-12-31"``).

    Returns:
        A list of cost-type *names* recorded for that report date, sorted
        alphabetically.
    """
    return list_cost_types_for_report(report_date)


@make_tool
def get_unrecognized_cost_tool(report_date: str, cost_type: str) -> dict:
    """Retrieve the raw unrecognized cost for a given date and category.

    Args:
        report_date: Report date in ``YYYY-MM-DD`` format.
        cost_type:   Exact cost-type name (e.g. ``"unvested_stock_awards"``).

    Returns:
        A dictionary ``{"amount": float, "unit": str}`` if the pair exists,
        otherwise an empty dictionary.
    """
    payload = get_unrecognized_cost(report_date, cost_type)
    return {} if payload is None else payload


@make_tool
def normalise_amount_to_billions_tool(amount: float, unit: str) -> float:
    """Convert a monetary *amount* to billions of USD.

    Args:
        amount: Numeric monetary value.
        unit:   Unit in which *amount* is expressed – either ``"billion"`` or
                ``"million"`` (case-insensitive).

    Returns:
        The same value expressed in **billions** of USD.
    """
    return normalise_amount_to_billions(amount, unit)


@make_tool
def get_recognition_period_tool(report_date: str, cost_type: str) -> float:
    """Return the recognition period (years) for a cost entry.

    Args:
        report_date: Report date ``YYYY-MM-DD``.
        cost_type:   Cost-type name.

    Returns:
        Weighted-average recognition period in years.  If the pair is missing
        the function returns ``0.0`` so the agent can detect the anomaly.
    """
    period = get_recognition_period(report_date, cost_type)
    return 0.0 if period is None else period


@make_tool
def compute_annualised_cost_tool(total_cost_billion: float, recognition_period_years: float) -> float:
    """Compute an annual figure from a multi-year total.

    Args:
        total_cost_billion: Unrecognized cost expressed in billions of USD.
        recognition_period_years: Number of years over which the cost will be
            recognised.

    Returns:
        Annualised cost (billions of USD per year).
    """
    return compute_annualised_cost(total_cost_billion, recognition_period_years)


# The following helper is a deliberate distraction; it is not needed for the
# optimal reasoning chain but is exposed to increase the search space.
@make_tool
def aggregate_unrecognized_cost_by_year_tool(fiscal_year: int, cost_type: str) -> float:
    """Aggregate unrecognized costs for an entire fiscal year.

    Args:
        fiscal_year: Four-digit year (e.g. ``2009``).
        cost_type:   Cost-type name.

    Returns:
        Sum of all unrecognized costs (billions) for that fiscal year and
        category.
    """
    return aggregate_unrecognized_cost_by_year(fiscal_year, cost_type)

###############################################################################
#                         Build the *smolagents* agent                        #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and configure the LLM agent wired to our toolset.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    OpenAI (or compatible) API key.
        api_base:   Optional custom API base URL.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """
    tools = [
        list_cost_types_for_report_tool,
        get_unrecognized_cost_tool,
        normalise_amount_to_billions_tool,
        get_recognition_period_tool,
        compute_annualised_cost_tool,
        aggregate_unrecognized_cost_by_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # rich trace for debugging
        return_full_result=True,
    )

###############################################################################
#                                   CLI                                       #
###############################################################################


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the detailed reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or compatible)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert messages to a JSON-serialisable format for inspection
    messages_serialised = [
        m.to_openai() if hasattr(m, "to_openai") else str(m) for m in run_result.messages
    ]
    Path(args.output_verbose).write_text(json.dumps({"answer": final_answer, "messages": messages_serialised}, indent=2))


if __name__ == "__main__":
    main()
