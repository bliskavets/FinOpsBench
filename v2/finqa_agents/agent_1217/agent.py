import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents must be available in the execution env.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool  # decorator that exposes functions
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Business-logic helpers (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
import tools_augmented as _t

###############################################################################
#                                Tool wrappers                               #
###############################################################################

@tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of all company *names* present.

    Returns:
        List[str]: A→Z sorted company names.
    """

    return _t.list_companies()


@tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name (str): Exact legal name, e.g. "Entergy Corporation".

    Returns:
        int: Primary-key value used as FK in other tables.
    """

    return _t.get_company_id_by_name(company_name)


@tool
def list_segments_for_company_tool(company_id: int) -> List[str]:
    """List business-segment names for a given company.

    Args:
        company_id (int): Identifier obtained from ``get_company_id_by_name_tool``.

    Returns:
        List[str]: Segment names sorted alphabetically.
    """

    return _t.list_segments_for_company(company_id)


@tool
def get_segment_id_by_name_tool(company_id: int, segment_name: str) -> int:
    """Return the segment identifier for a *company/segment* pair.

    Args:
        company_id (int): Parent company identifier.
        segment_name (str): Exact segment name, e.g. "Wholesale Commodities".

    Returns:
        int: Segment primary key.
    """

    return _t.get_segment_id_by_name(company_id, segment_name)


@tool
def list_available_metrics_tool() -> List[str]:
    """Return all financial metric names stored in the database.

    Returns:
        List[str]: Metric names (e.g. ["gross_revenue", "net_revenue"]).
    """

    return _t.list_available_metrics()


@tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Translate a metric name into its numeric identifier.

    Args:
        metric_name (str): Exact metric label such as "net_revenue".

    Returns:
        int: Metric primary key.
    """

    return _t.get_metric_id_by_name(metric_name)


@tool
def get_financial_metric_value_tool(segment_id: int, metric_id: int, fiscal_year: int) -> float:
    """Fetch a financial value (USD millions) for a metric/segment/year.

    Args:
        segment_id (int): Segment identifier.
        metric_id (int): Metric identifier (e.g. from ``get_metric_id_by_name_tool``).
        fiscal_year (int): Four-digit fiscal year (e.g. 2013).

    Returns:
        float: Amount expressed in millions of U.S. dollars.
    """

    return _t.get_financial_metric_value(segment_id, metric_id, fiscal_year)


@tool
def calculate_percentage_change_tool(previous: float, current: float) -> float:
    """Compute percentage change from *previous* to *current*.

    Args:
        previous (float): Earlier value (denominator).
        current (float): Later value (numerator).

    Returns:
        float: Percentage change rounded to one decimal place.
    """

    return _t.calculate_percentage_change(previous, current)

###############################################################################
#               Optional / decoy tools – add noise to search space           #
###############################################################################

@tool
def get_operating_income_tool(segment_id: int, fiscal_year: int) -> float:
    """Return operating income for *segment* in *year* (decoy tool).

    Args:
        segment_id (int): Segment identifier.
        fiscal_year (int): Fiscal year of interest.

    Returns:
        float: Operating income in millions of USD.
    """

    return _t.get_operating_income(segment_id, fiscal_year)


@tool
def get_gross_revenue_tool(segment_id: int, fiscal_year: int) -> float:
    """Return gross revenue for *segment* in *year* (decoy tool).

    Args:
        segment_id (int): Segment identifier.
        fiscal_year (int): Fiscal year of interest.

    Returns:
        float: Gross revenue in millions of USD.
    """

    return _t.get_gross_revenue(segment_id, fiscal_year)

###############################################################################
#                              Agent factory                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all declared tools.

    Args:
        model_name (str, optional): Chat-model name. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (str, optional): OpenAI API key. May also come from env var.
        api_base (str, optional): Alternative OpenAI base URL.

    Returns:
        ToolCallingAgent: Configured agent instance.
    """

    tool_objects = [
        list_companies_tool,
        get_company_id_by_name_tool,
        list_segments_for_company_tool,
        get_segment_id_by_name_tool,
        list_available_metrics_tool,
        get_metric_id_by_name_tool,
        get_financial_metric_value_tool,
        calculate_percentage_change_tool,
        # decoys
        get_operating_income_tool,
        get_gross_revenue_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                CLI entry-point                             #
###############################################################################

def main() -> None:
    """Run the agent on a provided system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's **final answer**")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = getattr(result, "output", str(result)).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    trace = {
        "output": final_answer,
        "messages": str(result.messages) if hasattr(result, "messages") else "",
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()
