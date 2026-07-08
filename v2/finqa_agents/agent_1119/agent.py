import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – eval env must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run agent.py. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    list_metrics_for_company,
    get_metric_id,
    list_years_for_metric,
    get_yearly_amount,
    calculate_difference,
    peek_random_financial_fact,
)

################################################################################
#                             TOOL  WRAPPERS                                   #
# Each wrapper below is decorated with @tool from *smolagents*.  The decorator  #
# inspects the docstring to build a JSON schema, therefore **every argument**   #
# must be documented.  Failure to do so raises DocstringParsingException.       #
################################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all company names in the data base.

    Returns:
        A list where each element is a string containing a company name.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company *name* into its internal numeric identifier.

    Args:
        company_name: The exact company name (case-sensitive) as returned by
            ``list_companies_tool``.

    Returns:
        The integer ``company_id`` corresponding to *company_name*.
    """

    return get_company_id(company_name)


@_make_tool
def list_metrics_for_company_tool(company_id: int) -> List[str]:
    """List the distinct financial metrics recorded for a company.

    Args:
        company_id: The numeric identifier obtained from
            ``get_company_id_tool``.

    Returns:
        A list of metric names (e.g., "net revenue", "EBITDA") sorted
        alphabetically.
    """

    return list_metrics_for_company(company_id)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Convert a metric *name* to its internal numeric identifier.

    Args:
        metric_name: The human-readable name of the metric (e.g., "net revenue").

    Returns:
        The integer ``metric_id`` for the supplied *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_for_metric_tool(company_id: int, metric_id: int) -> List[int]:
    """Return fiscal years that contain data for a given company & metric.

    Args:
        company_id: Numeric identifier of the company (see
            ``get_company_id_tool``).
        metric_id:  Numeric identifier of the metric (see
            ``get_metric_id_tool``).

    Returns:
        A list of integers representing fiscal years, sorted ascending.
    """

    return list_years_for_metric(company_id, metric_id)


@_make_tool
def get_yearly_amount_tool(company_id: int, metric_id: int, year: int) -> float:
    """Retrieve the amount (in millions USD) for a specific company/metric/year.

    Args:
        company_id: Numeric identifier of the company.
        metric_id:  Numeric identifier of the metric.
        year:       Four-digit fiscal year (e.g., 2004).

    Returns:
        The financial amount stored in the database, expressed in millions of
        U.S. dollars.
    """

    return get_yearly_amount(company_id, metric_id, year)


@_make_tool
def calculate_difference_tool(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Compute *new_value − old_value* and round to a specified number of decimals.

    Args:
        new_value:  The more recent value (e.g., 2004 net revenue).
        old_value:  The older value to compare against (e.g., 2003 net revenue).
        decimals:   The number of decimal places to round the result to.
                     Defaults to **1**.

    Returns:
        The difference between the two values rounded to *decimals* decimal
        places.
    """

    return calculate_difference(new_value, old_value, decimals)


@_make_tool
def peek_random_financial_fact_tool() -> str:
    """Return a random (possibly irrelevant) financial fact from the database.

    Returns:
        A single string that contains a random company/metric/year/amount fact.
    """

    return peek_random_financial_fact()


################################################################################
#                         BUILD  THE  TOOL-CALLING  AGENT                       #
################################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our toolkit.

    Args:
        model_name: The chat model ID to use (e.g., ``gpt-3.5-turbo-0613``).
        api_key:    API key for the LLM provider; ``None`` if not required in
                     the execution environment.
        api_base:   Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` ready to run.
    """

    tools = [
        list_companies_tool,
        get_company_id_tool,
        list_metrics_for_company_tool,
        get_metric_id_tool,
        list_years_for_metric_tool,
        get_yearly_amount_tool,
        calculate_difference_tool,
        peek_random_financial_fact_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # allow sufficient reasoning depth
        verbosity_level=20,    # include reasoning chain in verbose output
        return_full_result=True,
    )


################################################################################
#                                 CLI  MAIN                                    #
################################################################################

def main():  # pragma: no cover – called by external test harness
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning / tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Optional non-default API base URL")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build and execute the agent
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
