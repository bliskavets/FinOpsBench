import argparse
import json
import os
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "`pip install smolagents` and ensure any required API keys are set."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    list_balance_categories,
    get_category_code_by_keyword,
    get_balance,
    list_balances_for_category,
    list_tax_audit_events,
    compute_average,
)

###############################################################################
#              Wrap low-level functions as smolagents Tool objects            #
###############################################################################


@make_tool
def list_fiscal_years_tool() -> list[int]:
    """Return **all** fiscal years available in the accounting database."""

    return list_fiscal_years()


@make_tool
def list_balance_categories_tool() -> list[tuple[str, str]]:
    """Return every balance-category *code* together with its description."""

    return list_balance_categories()


@make_tool
def get_category_code_by_keyword_tool(description_keyword: str) -> str:
    """Search category descriptions and return the first code containing *description_keyword*.

    Args:
        description_keyword: Case-insensitive substring to look for inside the
            category descriptions (e.g. "Ending Balance").

    Returns:
        The category code that matches, such as ``"EB"``.
    """

    return get_category_code_by_keyword(description_keyword)


@make_tool
def get_balance_tool(year: int, category_code: str) -> float:
    """Return the balance (in millions) for the requested fiscal *year* and *category_code*.

    Args:
        year: Fiscal year to query (e.g. 2009).
        category_code: Balance-category code such as ``"EB"``.

    Returns:
        Numeric balance expressed in millions of USD.
    """

    return get_balance(year, category_code)


@make_tool
def list_balances_for_category_tool(category_code: str) -> dict[int, float]:
    """Return a mapping ``{year → amount}`` for the supplied *category_code*.

    Args:
        category_code: Balance-category code (e.g. ``"EB"``).

    Returns:
        Dictionary keyed by fiscal year with amounts in millions of USD.
    """

    return list_balances_for_category(category_code)


@make_tool
def list_tax_audit_events_tool(year: int) -> list[tuple[str, float]]:
    """Return the tax-audit events recorded for *year* (potential distraction).

    Args:
        year: Fiscal year whose audit events should be retrieved.

    Returns:
        A list of ``(event_type, impact)`` tuples.
    """

    return list_tax_audit_events(year)


@make_tool
def compute_average_tool(values: list[float]) -> float:
    """Compute the arithmetic mean of *values* (rounded to one decimal place).

    Args:
        values: Sequence of numeric values.

    Returns:
        The mean of ``values`` rounded to one decimal.
    """

    return compute_average(values)


###############################################################################
#                           Agent construction                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to our finance tools."""

    tool_objects = [
        list_fiscal_years_tool,
        list_balance_categories_tool,
        get_category_code_by_keyword_tool,
        get_balance_tool,
        list_balances_for_category_tool,
        list_tax_audit_events_tool,
        compute_average_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # store reasoning details for debugging
        return_full_result=True,
    )


###############################################################################
#                                CLI                                          #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent end-to-end and persist its answer & reasoning."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # Normalise return structure
    if isinstance(result, str):
        final_answer = result.strip()
        messages_serialised = ""
    else:
        final_answer = str(result.output).strip()
        try:
            messages_serialised = json.dumps(result.messages, ensure_ascii=False)
        except Exception:  # noqa: BLE001
            messages_serialised = str(result.messages)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(messages_serialised, encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()