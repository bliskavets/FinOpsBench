import argparse
import json
from pathlib import Path
from typing import List, Union, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plan_categories_by_status,
    get_metric_value,
    add_numbers,
    subtract_numbers,
)

###############################################################################
# smolagents requires each exposed tool to have a *complete* Google-style
# docstring – every argument must be documented – so that it can auto-generate
# the JSON schema passed to the model.  Failing to do so raises a
# DocstringParsingException.  We therefore ensure each wrapper below contains
# explicit "Args:" / "Returns:" sections that enumerate all parameters.
###############################################################################

@_tool
def list_plan_categories_by_status_tool(approval_status: str) -> List[str]:
    """Return plan-category names that match *approval_status*.

    Args:
        approval_status: One of "approved", "not approved", or "terminated".

    Returns:
        A list containing every plan-category string in the database that has
        the specified approval-status.
    """
    return list_plan_categories_by_status(approval_status)


@_tool
def get_metric_value_tool(plan_category: str, fiscal_year: int, metric_name: str) -> Union[int, float]:  # noqa: E501
    """Retrieve a single numeric metric for *plan_category* and *fiscal_year*.

    Args:
        plan_category: Descriptive label of the plan category stored in the DB.
        fiscal_year:   The fiscal year to query (e.g. 2009).
        metric_name:   One of "shares_to_be_issued", "securities_remaining", or
                       "weighted_avg_exercise_price".

    Returns:
        Integer for share-count metrics and float for price metrics.
    """
    return get_metric_value(plan_category, fiscal_year, metric_name)


@_tool
def add_numbers_tool(first: Union[int, float], second: Union[int, float]) -> Union[int, float]:
    """Return the arithmetic sum of *first* and *second*.

    Args:
        first:  The first addend (integer or float).
        second: The second addend (integer or float).

    Returns:
        The numeric sum of *first* + *second* (same type as inputs).
    """
    return add_numbers(first, second)


@_tool
def subtract_numbers_tool(minuend: Union[int, float], subtrahend: Union[int, float]) -> Union[int, float]:
    """Return *minuend − subtrahend*.

    Args:
        minuend:     The value from which *subtrahend* is to be subtracted.
        subtrahend:  The value that will be subtracted from *minuend*.

    Returns:
        The arithmetic difference (integer or float).
    """
    return subtract_numbers(minuend, subtrahend)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent wired with the four tools above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent."""

    tools = [
        list_plan_categories_by_status_tool,
        get_metric_value_tool,
        add_numbers_tool,
        subtract_numbers_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,      # more than enough for this task
        verbosity_level=1, # keep logs minimal
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – conforms to the evaluation harness specification
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent and persist both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the financial-domain QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path where the JSON trace will be stored")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist the plain-text answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 5️⃣  Persist a verbose JSON artefact (messages and final answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
