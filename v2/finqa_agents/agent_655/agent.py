import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_total_net_cash_financing,
    list_category_names,
    get_transactions_for_category,
    sum_amounts,
    absolute_value,
    get_fiscal_year_commentary,
)

# ---------------------------------------------------------------------------
# Each helper is wrapped with the @tool decorator so that smolagents can expose
# it to the language model.  **IMPORTANT**: The docstring must describe EVERY
# argument; otherwise smolagents raises a DocstringParsingException.  We follow
# the Google-style docstring convention as required by the library.
# ---------------------------------------------------------------------------


@_tool
def get_total_net_cash_financing_tool(year: int) -> float:
    """Return the signed net cash provided (+) or used (–) by financing activities.

    Args:
        year: The fiscal year for which to retrieve the net cash figure. For
            example, use ``2018`` to obtain the amount for fiscal year 2018.

    Returns:
        The signed net cash from financing activities expressed in **millions
        of U.S. dollars**.  A negative value represents a net cash outflow
        (cash *used*), while a positive value represents a net cash inflow.
    """
    return get_total_net_cash_financing(year)


@_tool
def list_category_names_tool() -> List[str]:
    """List every financing cash-flow category recorded in the database.

    Returns:
        A list of category names such as ``["share_repurchases", "cash_dividends", …]``.
    """
    return list_category_names()


@_tool
def get_transactions_for_category_tool(year: int, category_name: str) -> List[float]:
    """Retrieve all cash-flow transaction amounts for a given category & year.

    Args:
        year: The fiscal year of interest, e.g. ``2018``.
        category_name: The financing category whose transactions you need – for
            example, ``"share_repurchases"`` or ``"cash_dividends"``.

    Returns:
        A list of **signed** transaction amounts (in millions of USD).  Negative
        numbers denote cash outflows; positive numbers denote cash inflows.
    """
    return get_transactions_for_category(year, category_name)


@_tool
def sum_amounts_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numeric values.

    Args:
        numbers: A list of ``int`` or ``float`` values to be added together.

    Returns:
        The sum of the provided numbers as a ``float``.
    """
    return sum_amounts(numbers)


@_tool
def absolute_value_tool(number: float) -> float:
    """Return the absolute (non-negative) value of *number*.

    Args:
        number: A numeric value that may be positive or negative.

    Returns:
        The non-negative magnitude of *number* as a ``float``.
    """
    return absolute_value(number)


@_tool
def get_fiscal_year_commentary_tool(year: int) -> str:
    """Fetch the narrative commentary stored for a specific fiscal year.

    This information is *not required* to answer the main question but is
    provided as an additional (potentially distracting) tool.

    Args:
        year: The fiscal year whose commentary you wish to retrieve.

    Returns:
        A plain-text string containing the management commentary for *year*.
    """
    return get_fiscal_year_commentary(year)


# ---------------------------------------------------------------------------
# Helper – assemble the ToolCallingAgent wired with all tool objects
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a smolagents ``ToolCallingAgent`` with the finance tools attached.

    Args:
        model_name: The chat model ID (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:   The OpenAI API key.  Can be ``None`` if the environment
            variable ``OPENAI_API_KEY`` is set instead.
        api_base:  Optional custom base URL for the OpenAI API.

    Returns:
        A configured ``ToolCallingAgent`` ready to execute prompts.
    """
    tool_objects: List[Tool] = [
        get_total_net_cash_financing_tool,
        list_category_names_tool,
        get_transactions_for_category_tool,
        sum_amounts_tool,
        absolute_value_tool,
        get_fiscal_year_commentary_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=1,
    )


# ---------------------------------------------------------------------------
# CLI entry-point demanded by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial Q&A agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (text).")
    parser.add_argument("--output_verbose", required=True, help="Where to write the full JSON run record.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model ID to use.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var can also be used).")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the OpenAI API.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and run it
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Extract and persist outputs
    try:
        final_answer: str = agent_result.output.strip()
        verbose_payload = {
            "output": agent_result.output,
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
        }
    except AttributeError:
        # Fall-back in case the library returns a raw string instead of a result object
        final_answer = str(agent_result).strip()
        verbose_payload = {"output": final_answer, "messages": []}

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
