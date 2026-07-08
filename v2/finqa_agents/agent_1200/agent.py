import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as err:  # pragma: no cover – evaluation env supplies it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n" + str(err)
    )

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_acquisitions_for_target,
    list_financial_metrics,
    get_metric_value,
    list_available_years,
    get_yearly_balance_sheet,
    compute_debt_to_assets_ratio,
)

###############################################################################
# Wrapper layer – expose each helper as a *smolagents* Tool
###############################################################################


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return the names of **all** companies present in the synthetic finance DB.

    Returns:
        List[str]: Alphabetically sorted list with every company name that
            exists in the database.
    """

    return list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name (str): Human-readable name of the company (case-insensitive).

    Returns:
        Optional[int]: Numeric *company_id* used internally by the DB, or
            ``None`` if the company does not exist.
    """

    return get_company_id(company_name)


@_make_tool
def list_acquisitions_for_target_tool(target_name: str) -> List[Dict[str, Any]]:
    """Return acquisition events where *target_name* was the acquired company.

    Args:
        target_name (str): Name of the target company (case-insensitive).

    Returns:
        List[Dict[str, Any]]: Each dict represents one acquisition with keys
        ``id, acquirer_company, target_company, announcement_date, close_date,
        consideration, headline_price_mil``.
    """

    return list_acquisitions_for_target(target_name)


@_make_tool
def list_financial_metrics_tool(acquisition_id: int) -> List[str]:
    """List all metric names recorded for a given acquisition.

    Args:
        acquisition_id (int): Internal numeric identifier of an acquisition.

    Returns:
        List[str]: Metric names registered for this acquisition (e.g.
        ``[\"total_assets_acquired\", ...]``).
    """

    return list_financial_metrics(acquisition_id)


@_make_tool
def get_metric_value_tool(acquisition_id: int, metric_name: str) -> Optional[float]:
    """Fetch a specific metric’s value (in millions) for an acquisition.

    Args:
        acquisition_id (int): Internal numeric identifier of an acquisition.
        metric_name (str): Name of the metric to retrieve (case-insensitive).

    Returns:
        Optional[float]: Metric value expressed in millions, or ``None`` if the
            metric is absent.
    """

    return get_metric_value(acquisition_id, metric_name)

# ---------------------------------------------------------------------------
# Supplementary (distractor) tools – not required for the optimal path
# ---------------------------------------------------------------------------


@_make_tool
def list_available_years_tool(company_name: str) -> List[int]:
    """Return fiscal years for which balance-sheet data exist.

    Args:
        company_name (str): Name of the company.

    Returns:
        List[int]: Sorted list of fiscal-year integers available for the given
            company.
    """

    return list_available_years(company_name)


@_make_tool
def get_yearly_balance_sheet_tool(company_name: str, fiscal_year: int) -> Optional[tuple]:
    """Return a company’s year-end balance sheet (noise helper).

    Args:
        company_name (str): Company’s name.
        fiscal_year (int): Fiscal year of interest.

    Returns:
        Optional[Tuple[float, float]]: Tuple ``(total_assets_mil, total_liabilities_mil)``
            if available, otherwise ``None``.
    """

    return get_yearly_balance_sheet(company_name, fiscal_year)


@_make_tool
def compute_debt_to_assets_ratio_tool(acquisition_id: int) -> Optional[float]:
    """Convenience helper returning liabilities / assets for an acquisition.

    Args:
        acquisition_id (int): Internal id of the acquisition.

    Returns:
        Optional[float]: Debt-to-assets ratio rounded to three decimals or
            ``None`` if the necessary metrics are missing.
    """

    return compute_debt_to_assets_ratio(acquisition_id)

###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our tool wrappers.

    Args:
        model_name (str): Hugging Face / OpenAI model identifier.
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Custom base URL for the model endpoint.

    Returns:
        ToolCallingAgent: Configured agent object ready to run.
    """

    tools = [
        list_company_names_tool,
        get_company_id_tool,
        list_acquisitions_for_target_tool,
        list_financial_metrics_tool,
        get_metric_value_tool,
        # supplementary tools (distractors)
        list_available_years_tool,
        get_yearly_balance_sheet_tool,
        compute_debt_to_assets_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,  # include reasoning trace
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the financial Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final plain answer")
    parser.add_argument("--output_verbose", required=True, help="Where to write JSON with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and run it
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer = run_result.output.strip()
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": run_result.output,
        "messages": [str(m) for m in getattr(run_result, "messages", [])],
        "intermediate_steps": getattr(run_result, "intermediate_steps", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
