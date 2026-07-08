import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as e:  # pragma: no cover – evaluation infra will provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    get_company_id,
    get_eps,
    get_share_count,
    get_reported_financial_metric,
    list_metrics_for_year,
    get_reported_net_income,
)

###############################################################################
# 🛠️  Wrap each domain function with smolagents @tool decorator
###############################################################################


@_tool
def list_available_companies_tool() -> List[str]:
    """Return all company names present in the database."""

    return list_available_companies()


@_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric ID for the given company.

    Args:
        company_name: Exact company name as stored in the DB.
    Returns:
        Integer company_id corresponding to *company_name*.
    """

    return get_company_id(company_name)


@_tool
def get_eps_tool(company_id: int, fiscal_year: int, eps_type: str = "basic") -> float:
    """Return earnings-per-share for the requested company / year.

    Args:
        company_id: Internal numeric identifier of the company.
        fiscal_year: Four-digit fiscal year (e.g., 2007).
        eps_type: "basic" or "diluted" (defaults to "basic").
    Returns:
        EPS in USD per share (float).
    """

    return get_eps(company_id, fiscal_year, eps_type=eps_type)


@_tool
def get_share_count_tool(
    company_id: int, fiscal_year: int, share_type: str = "basic"
) -> float:
    """Return weighted-average share count (in millions).

    Args:
        company_id: Internal numeric identifier of the company.
        fiscal_year: Four-digit fiscal year of interest.
        share_type: "basic" or "diluted" (defaults to "basic").
    Returns:
        Share count in millions (float).
    """

    return get_share_count(company_id, fiscal_year, share_type=share_type)


@_tool
def get_reported_financial_metric_tool(
    company_id: int, fiscal_year: int, metric_name: str
) -> Optional[float]:
    """Return a stored financial metric, if it exists.

    Args:
        company_id: Internal numeric identifier of the company.
        fiscal_year: Year for which to retrieve the metric.
        metric_name: Name of the metric (e.g., "net_income").
    Returns:
        The metric value as float when available; otherwise *None*.
    """

    return get_reported_financial_metric(company_id, fiscal_year, metric_name)


@_tool
def list_metrics_for_year_tool(company_id: int, fiscal_year: int) -> List[str]:
    """List all metric names stored for a company in a specific year.

    Args:
        company_id: Internal numeric identifier of the company.
        fiscal_year: Four-digit fiscal year.
    Returns:
        A list of metric names (str).
    """

    return list_metrics_for_year(company_id, fiscal_year)


@_tool
def get_reported_net_income_tool(company_id: int, fiscal_year: int) -> Optional[float]:
    """Return the recorded net-income value, if present.

    Args:
        company_id: Internal numeric identifier of the company.
        fiscal_year: Year of interest.
    Returns:
        Net income in millions of USD when stored; otherwise *None*.
    """

    return get_reported_net_income(company_id, fiscal_year)


# ---------------------------------------------------------------------------
# Helper – convert ChatMessage objects (or any unserialisable objects) to dict
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Dict[str, Any]]:
    """Convert a list of ChatMessage-like objects into JSON-serialisable dicts."""

    serialised: List[Dict[str, Any]] = []
    for m in messages:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if role is not None and content is not None:
            serialised.append({"role": role, "content": content})
        else:
            serialised.append({"repr": str(m)})
    return serialised


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to all declared tools."""

    tools = [
        list_available_companies_tool,
        get_company_id_tool,
        get_eps_tool,
        get_share_count_tool,
        get_reported_financial_metric_tool,
        list_metrics_for_year_tool,
        get_reported_net_income_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple script
    """Run the agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool usage.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing agent reasoning & tool call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist concise answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose trace
    verbose_payload = {
        "final_output": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
