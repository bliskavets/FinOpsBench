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
except ImportError as exc:  # pragma: no cover – provided by the evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via  `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (augmented tool-layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    list_financial_metrics,
    get_financial_metric,
    get_revenue_change_components,
    get_gross_revenue,
    get_random_peer_comparison,
)

###############################################################################
#                              ───  WRAPPED TOOLS  ───
###############################################################################
# Each function below is wrapped with smolagents' `@tool` decorator so the LLM
# can invoke it.  The docstrings *must* describe every argument and return
# value, otherwise smolagents’ JSON-schema generator raises an error.
###############################################################################


@_make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Search for company names containing a *keyword*.

    Args:
        keyword: Case-insensitive substring to match inside company names.

    Returns:
        A list of matching company names ordered alphabetically.
    """

    return search_companies(keyword)


@_make_tool
def list_financial_metrics_tool(company_name: str, year: int) -> List[str]:
    """List available financial statement metrics for a given company/year.

    Args:
        company_name: Exact legal name of the company as stored in the DB.
        year: Fiscal year of interest (e.g. 2008).

    Returns:
        A list of metric names such as ``net_revenue`` or ``ebitda``.
    """

    return list_financial_metrics(company_name, year)


@_make_tool
def get_financial_metric_tool(company_name: str, year: int, metric_name: str) -> float:
    """Retrieve the numeric value for a specific financial metric.

    Args:
        company_name: Exact legal name of the company.
        year: Fiscal year.
        metric_name: Financial metric identifier returned by
            ``list_financial_metrics_tool`` (e.g. ``net_revenue``).

    Returns:
        The metric value expressed in *millions* of U.S. dollars.
    """

    return get_financial_metric(company_name, year, metric_name)


@_make_tool
def get_revenue_change_components_tool(company_name: str, base_year: int, target_year: int) -> List[List[Any]]:
    """Get variance components explaining the revenue change between two years.

    Args:
        company_name: Exact legal name of the company.
        base_year: The earlier year (e.g. 2007).
        target_year: The later year (e.g. 2008).

    Returns:
        A list where each element is ``[component_description: str, amount: float]``.
        Amounts are signed and expressed in *millions* of dollars.
    """

    # Convert tuple → list for JSON serialisation friendliness.
    return [list(t) for t in get_revenue_change_components(company_name, base_year, target_year)]


# ───────────────────────────── Distractor tools ────────────────────────────


@_make_tool
def get_gross_revenue_tool(company_name: str, year: int) -> float:
    """Return *gross* revenue – not required for the current question.

    Args:
        company_name: Exact legal name of the company.
        year: Fiscal year.

    Returns:
        Gross revenue in *millions* of U.S. dollars.
    """

    return get_gross_revenue(company_name, year)


@_make_tool
def get_random_peer_comparison_tool(company_name: str) -> Dict[str, float]:
    """Get net-revenue snapshots for a random peer group (pure distraction).

    Args:
        company_name: Exact legal name of the reference company.

    Returns:
        Mapping {peer_company_name: net_revenue_in_millions}.
    """

    return get_random_peer_comparison(company_name)


###############################################################################
#                          ───  AGENT CONSTRUCTION  ───
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a ``ToolCallingAgent`` wired to our wrapped tools."""

    wrapped_tools = [
        search_companies_tool,
        list_financial_metrics_tool,
        get_financial_metric_tool,
        get_revenue_change_components_tool,
        get_gross_revenue_tool,
        get_random_peer_comparison_tool,
    ]

    llm_model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=wrapped_tools,
        model=llm_model,
        max_steps=12,          # prevent runaway tool spam
        verbosity_level=20,    # include reasoning in verbose output
        return_full_result=True,
    )


###############################################################################
#                              ───  MAIN CLI  ───
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood is fine
    """Run the agent with a system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="Provider API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's messages & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 3️⃣  Run agent
    agent_result = agent.run(system_prompt)

    # Normalise result depending on smolagents version
    if isinstance(agent_result, str):
        final_answer = agent_result.strip()
        verbose_payload: Dict[str, Any] = {"output": final_answer}
    else:
        final_answer = str(agent_result.output).strip()
        verbose_payload = {
            "output": final_answer,
            "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
        }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
