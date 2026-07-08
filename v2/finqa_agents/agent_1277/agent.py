import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    get_reports_for_company,
    list_categories,
    get_depreciation_amount,
    compute_difference,
)

###############################################################################
# Thin wrappers that expose each helper as an *SMOL Agents* tool
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of company names present in the database.

    Returns:
        List[str]: A list containing the company names, sorted A→Z.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name (str): The exact name of the company whose identifier is requested.

    Returns:
        Optional[int]: The internal company id, or ``None`` if the name is not found.
    """

    return get_company_id(company_name)


@_make_tool
def get_reports_for_company_tool(
    company_id: int,
    report_type: Optional[str] = None,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> List[Dict]:
    """Return reports for a company that satisfy the optional filters.

    Args:
        company_id (int): Internal identifier of the company obtained with ``get_company_id_tool``.
        report_type (Optional[str]): Restrict to a given report type (e.g., "Schedule III").
        start_year (Optional[int]): Earliest fiscal year to include (inclusive).
        end_year (Optional[int]): Latest fiscal year to include (inclusive).

    Returns:
        List[Dict]: Each dict contains keys ``report_id``, ``fiscal_year`` and ``report_type``.
    """

    return get_reports_for_company(
        company_id=company_id,
        report_type=report_type,
        start_year=start_year,
        end_year=end_year,
    )


@_make_tool
def list_categories_tool(report_id: int) -> List[str]:
    """List all depreciation categories available inside the specified report.

    Args:
        report_id (int): Identifier of the report as returned by ``get_reports_for_company_tool``.

    Returns:
        List[str]: Sorted list of category names appearing in the report.
    """

    return list_categories(report_id)


@_make_tool
def get_depreciation_amount_tool(report_id: int, category: str) -> Optional[int]:
    """Retrieve the amount (in thousands USD) for a depreciation category in a report.

    Args:
        report_id (int): Identifier of the relevant report.
        category (str): Depreciation category name (e.g., "deductions").

    Returns:
        Optional[int]: The amount in thousands, or ``None`` if the category is not present.
    """

    return get_depreciation_amount(report_id, category)


@_make_tool
def compute_difference_tool(later_amount: int, earlier_amount: int) -> int:
    """Compute the arithmetic difference ``later_amount − earlier_amount``.

    Args:
        later_amount (int): Numerical amount representing the *later* period.
        earlier_amount (int): Numerical amount representing the *earlier* period.

    Returns:
        int: The resulting difference. A positive value indicates an increase.
    """

    return compute_difference(later_amount, earlier_amount)


###############################################################################
# Helper to construct the agent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to all available tools.

    Args:
        model_name (str): Identifier of the chat model to use.
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Alternate base URL for the API (if any).

    Returns:
        ToolCallingAgent: An agent instance ready to answer questions using our tools.
    """

    tools = [
        list_companies_tool,
        get_company_id_tool,
        get_reports_for_company_tool,
        list_categories_tool,
        get_depreciation_amount_tool,
        compute_difference_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI
###############################################################################

def main() -> None:
    """Entry-point executed via command-line."""

    parser = argparse.ArgumentParser(description="Run the financial Q&A agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path where the agent's full reasoning / tool history (JSON) will be saved",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternate base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(result.output).strip())

    verbose_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
