import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (must exist in the evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic comes from the augmented tool layer we created earlier
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    search_companies,
    get_company_id,
    list_available_metrics,
    get_metric_value,
    compute_percentage_change,
    get_revenue_components,
    explain_component,
)

###############################################################################
# 1.  Wrap each low-level Python function with `@tool` so the LLM can invoke it
###############################################################################

@_make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Return company names that *contain* the supplied keyword.

    Args:
        keyword: Case-insensitive substring to match against stored company
            names.

    Returns:
        A list of company names that contain the keyword.  An empty list is
        returned if no matches are found.
    """
    return search_companies(keyword)


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier for a specific company.

    Args:
        company_name: Exact legal name of the company as stored in the
            database (e.g., "Entergy Corporation").

    Returns:
        The integer primary-key of the company row.
    """
    return get_company_id(company_name)


@_make_tool
def list_available_metrics_tool(company_id: int) -> List[str]:
    """List all financial metrics recorded for the given company.

    Args:
        company_id: Primary-key obtained via ``get_company_id_tool``.

    Returns:
        A lexicographically-sorted list of metric names (e.g., "Net Revenue",
        "EBITDA").
    """
    return list_available_metrics(company_id)


@_make_tool
def get_metric_value_tool(company_id: int, metric_name: str, year: int) -> float:
    """Fetch the numeric value (USD-millions) for a metric and fiscal year.

    Args:
        company_id: Primary-key from the ``company`` table.
        metric_name: The metric to retrieve (e.g., "Net Revenue").
        year: Fiscal year of interest (e.g., 2017).

    Returns:
        The amount expressed in millions of USD.
    """
    return get_metric_value(company_id, metric_name, year)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        old_value: Baseline value.
        new_value: Comparison value.

    Returns:
        ``((new_value − old_value) / old_value) × 100``.
    """
    return compute_percentage_change(old_value, new_value)

# -------------------------- supplementary (distractor) -----------------------

@_make_tool
def get_revenue_components_tool(company_id: int, year: int) -> List[Tuple[str, float]]:
    """Return detailed revenue components for a given fiscal year.

    Args:
        company_id: Company primary-key.
        year: Fiscal year.

    Returns:
        A list of ``(component_name, amount_in_millions)`` tuples.  Provided for
        exploratory analysis; *not necessary* for the headline question.
    """
    return get_revenue_components(company_id, year)


@_make_tool
def explain_component_tool(component_name: str) -> str:
    """Provide a human-readable description for a revenue component.

    Args:
        component_name: The component’s short label (case-sensitive).

    Returns:
        A textual explanation if found, otherwise a fallback message.
    """
    return explain_component(component_name)

###############################################################################
# 2.  Build the smolagents ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure the ToolCallingAgent.

    Args:
        model_name: Chat model ID (e.g., ``gpt-3.5-turbo-0613``).
        api_key:   OpenAI API key (or ``None`` to rely on env var).
        api_base:  Optional override for the API base URL.

    Returns:
        A ready-to-use ``ToolCallingAgent`` object.
    """

    exposed_tools = [
        search_companies_tool,
        get_company_id_tool,
        list_available_metrics_tool,
        get_metric_value_tool,
        compute_percentage_change_tool,
        # distractors
        get_revenue_components_tool,
        explain_component_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=exposed_tools,
        model=llm,
        max_steps=12,          # optimal solution needs ~5 steps; give slack
        verbosity_level=20,    # capture detailed trace for debugging
        return_full_result=True,
    )

###############################################################################
# 3.  CLI entry-point so the evaluation harness can invoke the agent
###############################################################################

def main() -> None:  # noqa: D401 (we like imperative mood)
    """Run the LLM agent on the provided system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent (tool-calling).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent’s final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-completion model to use.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set in env).")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt provided by the test harness.
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and run it.
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist the plain answer.
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist a verbose JSON with the conversation and tool-call trace.
    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
