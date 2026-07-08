import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for `agent.py`. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented tool set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    get_company_id,
    list_available_metrics,
    get_metric_id,
    fetch_metric_value,
    compute_difference,
    calculate_average_metric,  # distractor – not needed for the optimal chain
)

# ---------------------------------------------------------------------------
# Wrap each python callable with smolagents' @tool decorator so the agent can
# call it.  The decorator introspects the docstring to build a JSON schema, so
# we MUST provide Google-style ``Args:`` / ``Returns:`` sections where every
# argument is documented.  Omitting a parameter description will raise a
# DocstringParsingException (which is what we are fixing now).
# ---------------------------------------------------------------------------


@_make_tool
def list_available_companies_tool() -> List[str]:
    """Return all company names present in the database.

    Returns:
        List[str]: A lexicographically sorted list of company names.
    """
    return list_available_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Convert a company name to its internal identifier.

    Args:
        company_name (str): Exact name of the company (case-sensitive).

    Returns:
        int: The corresponding ``company_id`` used by the database.
    """
    return get_company_id(company_name)


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all metric names stored in the liquidity database.

    Returns:
        List[str]: A lexicographically sorted list of metric names.
    """
    return list_available_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Convert a metric name to its internal identifier.

    Args:
        metric_name (str): Textual name of the metric (e.g., "cash and equivalents").

    Returns:
        int: The corresponding ``metric_id``.
    """
    return get_metric_id(metric_name)


@_make_tool
def fetch_metric_value_tool(company_id: int, metric_id: int, fiscal_year: int) -> int:
    """Fetch the value for a specific company/metric/year triple.

    Args:
        company_id (int): Internal identifier of the company.
        metric_id (int): Internal identifier of the metric.
        fiscal_year (int): Four-digit fiscal year (e.g., 2016).

    Returns:
        int: The stored value expressed in thousands of US dollars.
    """
    return fetch_metric_value(company_id, metric_id, fiscal_year)


@_make_tool
def compute_difference_tool(newer_value: int, older_value: int) -> int:
    """Return the arithmetic difference ``newer_value − older_value``.

    Args:
        newer_value (int): Figure for the more recent period.
        older_value (int): Figure for the earlier period.

    Returns:
        int: The computed change.
    """
    return compute_difference(newer_value, older_value)


# ────────────────────────────────────────────────────────────────────────────
# Distractor helper – not required for the correct reasoning chain
# ────────────────────────────────────────────────────────────────────────────


@_make_tool
def calculate_average_metric_tool(company_id: int, metric_id: int, start_year: int, end_year: int) -> float:
    """Calculate the average of a metric over a span of years.

    Args:
        company_id (int): Internal identifier for the company.
        metric_id (int): Internal identifier for the metric.
        start_year (int): First fiscal year in the averaging window.
        end_year (int): Last fiscal year in the averaging window.

    Returns:
        float: The mean value over the specified period (thousands of USD).
    """
    return calculate_average_metric(company_id, metric_id, start_year, end_year)


# All tools exposed to the agent
TOOLS = [
    list_available_companies_tool,
    get_company_id_tool,
    list_available_metrics_tool,
    get_metric_id_tool,
    fetch_metric_value_tool,
    compute_difference_tool,
    calculate_average_metric_tool,  # distractor
]


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the defined tools.

    Args:
        model_name (str): Chat model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key (str, optional): OpenAI-compatible API key.
        api_base (str, optional): Alternate base URL for the API.

    Returns:
        ToolCallingAgent: Ready-to-run agent.
    """

    chat_model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=chat_model,
        max_steps=12,          # generous budget
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the liquidity-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer to")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
