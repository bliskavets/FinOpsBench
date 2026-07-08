import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (is expected to exist in the evaluation env)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but is not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic (functions imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_metric_id,
    get_metric_amount_for_year,
    add_two_numbers,
    list_metrics_for_company,
    get_years_with_data,
)

###############################################################################
# Tool wrappers – converted into *smolagents* Tool objects via the decorator
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Return the surrogate *company_id* for the given company.

    Args:
        company_name: Exact name of the company (e.g. "Marathon Oil").

    Returns:
        The internal integer identifier that represents the company.
    """

    return get_company_id(company_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Return the surrogate *metric_id* for the specified metric name.

    Args:
        metric_name: Name of the financial metric (e.g. "asset retirement obligations").

    Returns:
        The internal integer identifier for the metric.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_metric_amount_for_year_tool(
    company_id: int, metric_id: int, year: int
) -> int:  # noqa: D401, E501
    """Retrieve the amount (in millions) for a (company, metric, year) triple.

    Args:
        company_id: Surrogate identifier obtained from ``get_company_id_tool``.
        metric_id:  Surrogate identifier obtained from ``get_metric_id_tool``.
        year:       Fiscal year of interest (e.g. 2007).

    Returns:
        Amount recorded in **millions of dollars**.
    """

    return get_metric_amount_for_year(company_id, metric_id, year)


@_make_tool
def add_two_numbers_tool(a: int, b: int) -> int:  # noqa: D401
    """Return *a + b* (simple arithmetic helper).

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        The sum ``a + b``.
    """

    return add_two_numbers(a, b)


# -----------------------------
# Convenience / distraction APIs
# -----------------------------


@_make_tool
def list_metrics_for_company_tool(company_name: str) -> List[str]:  # noqa: D401
    """List all metric names available for the specified company.

    Args:
        company_name: Exact company name.

    Returns:
        A list of metric names. *This tool is informational only.*
    """

    return list_metrics_for_company(company_name)


@_make_tool
def get_years_with_data_tool(company_name: str, metric_name: str) -> List[int]:  # noqa: D401, E501
    """List fiscal years that have data for the (company, metric) pair.

    Args:
        company_name: Exact company name.
        metric_name:  Exact metric name.

    Returns:
        A sorted list of years with available data. *Informational only.*
    """

    return get_years_with_data(company_name, metric_name)


###############################################################################
# Agent construction helper
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools.

    Args:
        model_name: Chat-model identifier understood by the OpenAI backend.
        api_key:    OpenAI API key (falls back to env var if ``None``).
        api_base:   Optional custom API base URL.

    Returns:
        A fully-configured ``ToolCallingAgent`` ready for inference.
    """

    tool_objects = [
        get_company_id_tool,
        get_metric_id_tool,
        get_metric_amount_for_year_tool,
        add_two_numbers_tool,
        list_metrics_for_company_tool,
        get_years_with_data_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=15,              # generous budget; evaluation will cap anyway
        verbosity_level=20,        # include tool call / reasoning in verbose out
        return_full_result=True,   # so we capture both answer & messages
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for smolagents"
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # `result` is a smolagents.run.Result because we used return_full_result=True
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
