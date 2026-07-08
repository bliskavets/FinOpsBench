import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic  (these functions actually hit the SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_sales_local,
    convert_to_usd,
    get_company_sales_usd,
    list_all_companies,
    get_company_segments,
    get_total_sales_usd_for_year,
)

# ---------------------------------------------------------------------------
# Tool wrappers exposed to the LLM
#  – Docstrings MUST follow the **Google** style expected by *smolagents*.
# ---------------------------------------------------------------------------


@make_tool
def get_company_sales_local_tool(company_name: str, year: int) -> Dict[str, Any]:
    """Return the sales figure originally reported by a company.

    Args:
        company_name: Case-insensitive exact name of the company (e.g. "Firth Rixson").
        year: Fiscal year (e.g. 2014).

    Returns:
        A dict with two keys:
            amount – numeric sales value as originally reported (float).
            currency – 3-letter ISO currency code of that figure (str).
    """
    return get_company_sales_local(company_name, year)


@make_tool
def convert_to_usd_tool(amount: float, currency_code: str, year: int) -> float:
    """Convert a monetary amount to U.S. dollars.

    Args:
        amount: Numeric amount expressed in *currency_code* units.
        currency_code: 3-letter ISO code of the source currency (e.g. "EUR").
        year: Fiscal year that corresponds to the amount (needed for FX rate).

    Returns:
        The USD-denominated value as a float.
    """
    return convert_to_usd(amount, currency_code, year)


@make_tool
def get_company_sales_usd_tool(company_name: str, year: int) -> float:
    """Return a company's sales for a given year already converted to USD.

    Args:
        company_name: Exact name of the company.
        year: Fiscal year.

    Returns:
        Sales amount expressed in U.S. dollars.
    """
    return get_company_sales_usd(company_name, year)


@make_tool
def list_all_companies_tool() -> List[str]:
    """List every company stored in the synthetic database.

    Returns:
        A list of company names in alphabetical order.
    """
    return list_all_companies()


@make_tool
def get_company_segments_tool(company_name: str) -> List[str]:
    """Retrieve the business segments associated with a company.

    Args:
        company_name: Name of the company whose segments you want to inspect.

    Returns:
        A list of segment names (may be empty).
    """
    return get_company_segments(company_name)


@make_tool
def get_total_sales_usd_for_year_tool(year: int) -> float:
    """Return the aggregate USD-denominated sales for **all** companies in a year.

    Args:
        year: Fiscal year.

    Returns:
        Total sales expressed in U.S. dollars.
    """
    return get_total_sales_usd_for_year(year)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the smolagents *ToolCallingAgent* wired to the tools above."""

    tool_objects = [
        get_company_sales_local_tool,
        convert_to_usd_tool,
        get_company_sales_usd_tool,
        list_all_companies_tool,
        get_company_segments_tool,
        get_total_sales_usd_for_year_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial comparison agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if required)")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the full agent trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": run_result.output,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
