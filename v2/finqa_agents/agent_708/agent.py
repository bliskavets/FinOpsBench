import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation harness will install deps
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions coming from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after smolagents is ensured
    list_companies,
    list_statement_types,
    list_items_in_statement,
    fetch_item_amount,
    compute_ratio,
    get_average_item_across_years,  # distractor
)

###############################################################################
# Wrapper helpers – expose each domain function as a JSON-schema compatible   #
# smolagents *tool*.  We **must** supply Google-style docstrings where every  #
# argument is explicitly documented; otherwise the automatic schema builder  #
# raises an exception (see the previous failure).                             #
###############################################################################


@_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies stored in the finance database.

    Returns:
        List[str]: Alphabetically-sorted list of company names.
    """

    return list_companies()


@_tool
def list_statement_types_tool(company_name: str, year: int) -> List[str]:
    """List every statement **type** available for a company in a year.

    Args:
        company_name (str): Exact name of the company (for example, "ACME Rail Corp").
        year (int): Fiscal year of interest (for example, 2010).

    Returns:
        List[str]: Statement types such as "cashflow", "balance_sheet", etc.
    """

    return list_statement_types(company_name, year)


@_tool
def list_items_in_statement_tool(company_name: str, year: int, statement_type: str) -> List[str]:
    """Return every *item_name* stored inside a specific financial statement.

    Args:
        company_name (str): Target company.
        year (int): Fiscal year.
        statement_type (str): Statement category (e.g., "cashflow").

    Returns:
        List[str]: Sorted list of item names contained in the statement.
    """

    return list_items_in_statement(company_name, year, statement_type)


@_tool
def fetch_item_amount_tool(
    company_name: str,
    year: int,
    statement_type: str,
    item_name: str,
    as_unit: str = "raw",
) -> float:
    """Retrieve a numeric *item* amount from the structured database.

    Args:
        company_name (str): Company that owns the statement.
        year (int): Fiscal year.
        statement_type (str): Statement category (e.g., "cashflow").
        item_name (str): Exact item name (e.g., "free_cash_flow").
        as_unit (str, optional): Desired unit – one of ``"raw"``, ``"million"``,
            or ``"billion"``. Defaults to ``"raw"``.

    Returns:
        float: Requested amount expressed in the selected unit.
    """

    return fetch_item_amount(company_name, year, statement_type, item_name, as_unit)


@_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute *numerator / denominator* rounded to a given precision.

    Args:
        numerator (float): Value to be divided (top of the fraction).
        denominator (float): Value by which to divide (bottom of the fraction).
        precision (int, optional): Number of decimal places to round to. Default is 2.

    Returns:
        float: Rounded ratio.
    """

    return compute_ratio(numerator, denominator, precision)


# ─────────────────────────────────────────────────────────────────────────────
# Distractor tool – completely irrelevant for the optimal solution, but kept  
# to increase search space.                                                   
# ─────────────────────────────────────────────────────────────────────────────


@_tool
def get_average_item_across_years_tool(company_name: str, item_name: str, as_unit: str = "billion") -> float:
    """Return the average *item* amount **across all years** for a company.

    Args:
        company_name (str): Target company.
        item_name (str): Item whose historic average is requested.
        as_unit (str, optional): Desired output unit ("million" or "billion"). Defaults to "billion".

    Returns:
        float: Average value for the requested item expressed in the selected unit.
    """

    return get_average_item_across_years(company_name, item_name, as_unit)


###############################################################################
# Factory – create a ready-to-run ToolCallingAgent                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to the finance-domain tools.

    Args:
        model_name (str, optional): Chat-model identifier recognised by the
            ``smolagents`` backend. Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): OpenAI API key. If ``None``, the environment
            variable ``OPENAI_API_KEY`` will be used.
        api_base (str, optional): Custom API base URL for non-OpenAI endpoints.

    Returns:
        ToolCallingAgent: Fully-configured agent ready to run.
    """

    tool_objects = [
        list_companies_tool,
        list_statement_types_tool,
        list_items_in_statement_tool,
        fetch_item_amount_tool,
        compute_ratio_tool,
        get_average_item_across_years_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point – required by the evaluation harness                        #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered finance agent and save raw / verbose outputs."""

    parser = argparse.ArgumentParser(description="Execute the tool-enabled finance agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain ONLY the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env OPENAI_API_KEY if omitted)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
