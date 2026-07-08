import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functionality coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    find_company_id,
    list_metrics,
    find_metric_id,
    get_metric_amount_by_ids,
    compute_growth_rate,
    format_percentage,
    get_operating_expenses,  # distractor
)

###############################################################################
# Wrap each plain Python function with the smolagents @tool decorator so that
# the LLM can invoke them.  IMPORTANT: the doc-string of *every* tool **must**
# describe all parameters, otherwise smolagents will raise a
# DocstringParsingException – that was the root-cause of the previous crash.
###############################################################################

@_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies in the database (sorted).

    Returns:
        List[str]: Lexicographically-sorted list with company names.
    """
    return list_companies()


@_tool
def find_company_id_tool(name: str) -> int:
    """Return the surrogate **company_id** for *name*.

    Args:
        name (str): Exact company name as stored in the DB (e.g., "Goldman Sachs").

    Returns:
        int: Internal numeric identifier for the company.
    """
    return find_company_id(name)


@_tool
def list_metrics_tool() -> List[str]:
    """Return the list of available metric names.

    Returns:
        List[str]: Metric names sorted alphabetically.
    """
    return list_metrics()


@_tool
def find_metric_id_tool(metric_name: str) -> int:
    """Return the surrogate **metric_id** for *metric_name*.

    Args:
        metric_name (str): Exact metric name (e.g., "pre_tax_earnings").

    Returns:
        int: Internal numeric identifier for the metric.
    """
    return find_metric_id(metric_name)


@_tool
def get_metric_amount_by_ids_tool(company_id: int, metric_id: int, year: int) -> float:
    """Retrieve the numeric *amount* for a (company, metric, year) triple.

    Args:
        company_id (int): Surrogate identifier from ``find_company_id``.
        metric_id (int): Surrogate identifier from ``find_metric_id``.
        year (int): Calendar year (e.g., 2011).

    Returns:
        float: Value expressed in millions of USD.
    """
    return get_metric_amount_by_ids(company_id, metric_id, year)


@_tool
def compute_growth_rate_tool(previous_year_value: float, current_year_value: float) -> float:
    """Calculate YoY growth percentage.

    Args:
        previous_year_value (float): Numeric value for the *prior* year.
        current_year_value  (float): Numeric value for the *current* year.

    Returns:
        float: Percentage growth (negative for decline).
    """
    return compute_growth_rate(previous_year_value, current_year_value)


@_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string.

    Args:
        value (float): Raw percentage (e.g., -34.723).
        decimals (int, optional): Number of decimal places to keep. Defaults to 1.

    Returns:
        str: Human-readable percentage with trailing "%" (e.g., "-34.7%").
    """
    return format_percentage(value, decimals)


# Distractor tool – not necessary for the optimal reasoning path
@_tool
def get_operating_expenses_tool(company_name: str, year: int) -> float:
    """Return *operating expenses* for *company_name* and *year*.

    Args:
        company_name (str): Company to query (e.g., "ACME Financial").
        year (int): Fiscal year.

    Returns:
        float: Operating expenses in millions of USD.
    """
    return get_operating_expenses(company_name, year)

###############################################################################
# Helper: build the ToolCallingAgent wired to our functions
###############################################################################

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and configure a *smolagents* ``ToolCallingAgent``.

    Args:
        model_name (str): Chat model ID (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Optional custom base URL for the OpenAI-compatible endpoint.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools = [
        list_companies_tool,
        find_company_id_tool,
        list_metrics_tool,
        find_metric_id_tool,
        get_metric_amount_by_ids_tool,
        compute_growth_rate_tool,
        format_percentage_tool,
        get_operating_expenses_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,           # stop-gap against infinite loops
        verbosity_level=20,     # include reasoning & tool calls in trace
        return_full_result=True,
    )

###############################################################################
# CLI wrapper
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent on the MD&A task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True,
                        help="JSON file capturing full reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613",
                        help="Chat model name to use via OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env or arg)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1) Load the system prompt text
    # --------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # --------------------------------------------------------------
    # 2) Build & execute agent
    # --------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)   # returns a smolagents.AgentResult

    final_answer: str = str(result.output).strip()

    # --------------------------------------------------------------
    # 3) Persist outputs
    # --------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Serialise verbose trace – convert each message to a string to guarantee JSON-serialisability
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()