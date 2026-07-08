import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# smolagents imports (light-weight agentic framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval environment
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level helpers (defined in our augmented tool file)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id,
    list_statement_ids,
    get_statement_version,
    get_statement_value,
    list_adjustments,
    get_adjustment_amount_by_keyword,
    get_quarterly_metric,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################
# NOTE: The @tool decorator from *smolagents* inspects the function signature  #
# and docstring to auto-generate the JSON schema for tool calling.  Therefore  #
# every function **must** have type hints on *all* parameters **and** on its   #
# return value.                                                                #
###############################################################################

@_make_tool
def find_company_id_tool(name_keyword: str) -> Optional[int]:
    """Locate a company and return its internal identifier.

    Args:
        name_keyword: Case-insensitive keyword that must appear in the
            company_name column.

    Returns:
        The integer company_id if a match is found; otherwise **None**.
    """
    return find_company_id(name_keyword)


@_make_tool
def list_statement_ids_tool(company_id: int, year: int, statement_type: str) -> List[int]:
    """List all financial-statement IDs that satisfy the supplied filters.

    Args:
        company_id: Numeric identifier of the company (see companies table).
        year: Fiscal year of interest (e.g., 2016).
        statement_type: Statement type, for example "net_revenue".

    Returns:
        A list of statement_id integers (possibly empty).
    """
    return list_statement_ids(company_id, year, statement_type)


@_make_tool
def get_statement_version_tool(statement_id: int) -> Optional[str]:
    """Return the *version* tag for a financial statement.

    Args:
        statement_id: Primary-key value of the financial statement.

    Returns:
        A string such as "reported" or "pro-forma", or **None** if the ID is
        unknown.
    """
    return get_statement_version(statement_id)


@_make_tool
def get_statement_value_tool(statement_id: int) -> Optional[int]:
    """Fetch the numeric value recorded in a financial statement.

    Args:
        statement_id: The target statement's primary key.

    Returns:
        The value (in millions, integer) or **None** when the ID does not exist.
    """
    return get_statement_value(statement_id)


@_make_tool
def list_adjustments_tool(statement_id: int) -> List[Dict[str, Any]]:
    """Retrieve **all** adjustments attached to a financial statement.

    Args:
        statement_id: Primary key of the financial statement.

    Returns:
        A list where each element is a dict with keys
        ``adjustment_id``, ``description``, and ``amount_millions``.
    """
    return list_adjustments(statement_id)


@_make_tool
def get_adjustment_amount_by_keyword_tool(statement_id: int, keyword: str) -> Optional[int]:
    """Return the signed amount for an adjustment whose description contains *keyword*.

    Args:
        statement_id: The parent statement's primary key.
        keyword: Case-insensitive substring expected in the adjustment's
            description.

    Returns:
        The signed amount (integer, millions) or **None** if not found.
    """
    return get_adjustment_amount_by_keyword(statement_id, keyword)


# ---------------------------- Distraction tool -----------------------------
@_make_tool
def get_quarterly_metric_tool(company_id: int, fiscal_quarter: str, metric: str) -> Optional[float]:
    """Fetch miscellaneous quarterly metrics (noise data).

    Args:
        company_id: Numeric identifier of the company.
        fiscal_quarter: Quarter label (e.g., "Q1-2016").
        metric: Name of the metric to retrieve (e.g., "wind_speed").

    Returns:
        The metric value (float) when present; otherwise **None**.
    """
    return get_quarterly_metric(company_id, fiscal_quarter, metric)

###############################################################################
#                              Agent factory                                  #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a ToolCallingAgent with our finance tools."""

    tool_objects = [
        find_company_id_tool,
        list_statement_ids_tool,
        get_statement_version_tool,
        get_statement_value_tool,
        list_adjustments_tool,
        get_adjustment_amount_by_keyword_tool,
        get_quarterly_metric_tool,  # distraction – intentionally exposed
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,
        verbosity_level=20,  # verbose for easier debugging
        return_full_result=True,
    )
    return agent

###############################################################################
#                              CLI driver                                     #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert messages to serialisable form (depends on smolagents version)
    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
