import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency – expected to be available inside the evaluation image
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (imported from our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    list_company_names,
    get_component_id,
    list_revenue_components,
    get_component_revenue,
    get_total_revenue,
    get_category_revenues,
    compute_percentage,
)

###############################################################################
# Tool wrappers
###############################################################################
# smolagents derives the JSON schema for each tool from *both* the type hints
# and the docstring.  Therefore, every argument **must** be documented in the
# docstring.  The earlier version missed that, which triggered a runtime error.
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier of *company_name*.

    Args:
        company_name: Name of the company to look up (case-insensitive).

    Returns:
        The `company_id` primary-key value from the database.
    """
    return get_company_id(company_name)


@_make_tool
def list_company_names_tool() -> List[str]:
    """List all company names present in the database.

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_company_names()


@_make_tool
def get_component_id_tool(component_name: str) -> int:
    """Return the identifier of a revenue component.

    Args:
        component_name: Exact name of the component (e.g. "Variable-Interest Entities (VIEs)").

    Returns:
        The component's primary-key identifier.
    """
    return get_component_id(component_name)


@_make_tool
def list_revenue_components_tool(category: Optional[str] = None) -> List[str]:
    """List the revenue component names.

    Args:
        category: Optional category filter (e.g. "SPE-related"). If omitted, all
            components are returned.

    Returns:
        A list of component names that satisfy the filter criterion.
    """
    return list_revenue_components(category)


@_make_tool
def get_component_revenue_tool(company_id: int, component_id: int, year: int) -> float:
    """Return revenue (in millions USD) for a *single* component.

    Args:
        company_id: Numeric identifier of the company.
        component_id: Numeric identifier of the revenue component.
        year: Fiscal year of interest (e.g. 2003).

    Returns:
        Revenue in millions of U.S. dollars.
    """
    return get_component_revenue(company_id, component_id, year)


@_make_tool
def get_total_revenue_tool(company_id: int, year: int) -> float:
    """Return the firm's total revenue for a particular year.

    Args:
        company_id: Numeric identifier of the company.
        year: Fiscal year (e.g. 2003).

    Returns:
        Total revenue in millions of U.S. dollars.
    """
    return get_total_revenue(company_id, year)


@_make_tool
def get_category_revenues_tool(company_id: int, category: str, year: int) -> Dict[str, float]:
    """Return revenues for *all* components that belong to *category*.

    Args:
        company_id: Numeric identifier of the company.
        category: Component category (e.g. "Markets").
        year: Fiscal year.

    Returns:
        Mapping from component name to revenue (millions USD).
    """
    return get_category_revenues(company_id, category, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute `part / whole * 100` and format as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.
        decimals: Number of decimal places in the output (default 1).

    Returns:
        A string like "7.5%" with *decimals* digits after the decimal point.
    """
    return compute_percentage(part, whole, decimals)


###############################################################################
# Agent factory – wires the LLM to the toolbox
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure the ToolCallingAgent used at evaluation time."""

    toolbox = [
        get_company_id_tool,
        list_company_names_tool,
        get_component_id_tool,
        list_revenue_components_tool,
        get_component_revenue_tool,
        get_total_revenue_tool,
        get_category_revenues_tool,
        compute_percentage_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolbox,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # include reasoning & tool-call traces in verbose output
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial analytics agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool history")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # ------------------------------------------------------------------
    # 2️⃣  Build & run the agent
    # ------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolAgentResult

    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # The messages may contain non-serialisable objects; convert to strings.
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
