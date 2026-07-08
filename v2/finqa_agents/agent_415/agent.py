import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – the evaluation environment is expected to include the
# ``smolagents`` package.  An explicit error is raised if it is missing so the
# root cause is obvious during automated testing.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id_by_name,
    list_metrics,
    get_metric_id,
    get_financial_data,
    get_unit_multiplier,
    convert_value_to_absolute,
    get_top_companies_by_net_income,
)

###############################################################################
#                                 WRAPPED TOOLS                               #
###############################################################################


@_tool
def list_companies_tool() -> List[str]:
    """Return the legal names of all companies present in the database."""
    return list_companies()


@_tool
def get_company_id_by_name_tool(official_name: str) -> int:
    """Get the internal numeric identifier for *official_name*.

    Args:
        official_name: The exact legal name of the company as stored in the
            database (e.g. "Hologic, Inc.").
    Returns:
        The integer primary-key corresponding to the company.
    """
    return get_company_id_by_name(official_name)


@_tool
def list_metrics_tool(category: str | None = None) -> List[str]:
    """List metric names available in the database.

    Args:
        category: Optional filter on `metric.category` (e.g. "money",
            "per_share").  Use `None` to retrieve *all* metrics.
    Returns:
        An alphabetically-sorted list of metric names.
    """
    return list_metrics(category)


@_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Look up the internal ID for *metric_name*.

    Args:
        metric_name: Human-readable metric label (e.g. "net_income").
    Returns:
        Integer primary-key for the requested metric.
    """
    return get_metric_id(metric_name)


@_tool
def get_financial_data_tool(company_id: int, year: int, metric_id: int) -> dict:
    """Fetch a numeric fact for a given company / year / metric.

    Args:
        company_id: Internal company identifier.
        year: Fiscal year of interest (e.g. 2007).
        metric_id: Internal metric identifier.
    Returns:
        A JSON-serialisable dict with keys ``value`` (float) and ``unit`` (str).
    """
    val, unit = get_financial_data(company_id, year, metric_id)
    return {"value": val, "unit": unit}


@_tool
def get_unit_multiplier_tool(unit_name: str) -> float:
    """Return the multiplier that converts *unit_name* into absolute USD.

    Args:
        unit_name: Symbolic unit label stored in the DB (e.g. "thousand_usd").
    Returns:
        Multiplier to obtain actual U.S. dollars.
    """
    return get_unit_multiplier(unit_name)


@_tool
def convert_value_to_absolute_tool(value: float, unit_name: str) -> float:
    """Convert *value* expressed in *unit_name* to absolute U.S. dollars.

    Args:
        value: Numeric amount stored in the DB.
        unit_name: Unit associated with the value (e.g. "thousand_usd").
    Returns:
        The amount in whole U.S. dollars.
    """
    return convert_value_to_absolute(value, unit_name)


@_tool
def get_top_companies_by_net_income_tool(year: int, n: int = 3) -> List[tuple]:
    """Retrieve the *n* companies with highest net income for *year*.

    Args:
        year: Fiscal year of interest.
        n: How many companies to return (default 3).
    Returns:
        A list of tuples ``(company_name, absolute_net_income_usd)`` sorted in
        descending order of income.
    """
    return get_top_companies_by_net_income(year, n)


###############################################################################
#                           AGENT CONSTRUCTION                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the wrapped tools above."""

    tool_objects = [
        list_companies_tool,
        get_company_id_by_name_tool,
        list_metrics_tool,
        get_metric_id_tool,
        get_financial_data_tool,
        get_unit_multiplier_tool,
        convert_value_to_absolute_tool,
        get_top_companies_by_net_income_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # ample budget for multi-hop reasoning
        verbosity_level=20,    # high verbosity aids debugging
        return_full_result=True,
    )
    return agent

###############################################################################
#                               CLI DRIVER                                    #
###############################################################################

def main() -> None:  # noqa: D401 – imperative script
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name passed through to smolagents")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load the static system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & execute agent
    # ------------------------------------------------------------------
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_blob = {
        "answer": final_answer,
        "messages": result.messages,  # smolagents messages are JSON-serialisable
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, default=str, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
