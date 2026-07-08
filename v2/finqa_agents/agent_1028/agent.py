import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (a lightweight LLM-with-tools framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the eval environment installs this
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`. "
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_expense_categories,
    search_expense_categories,
    get_expense_id,
    get_yoy_change,
    get_amortization_years,
    list_random_metric_names,
    get_random_metric,
)

###############################################################################
# Tool wrappers – every function is wrapped with `@_tool` so the LLM can call #
# it.  IMPORTANT: Smolagents requires *Google-style* or *Args:* docstrings     #
# where each argument is explicitly documented.                               #
###############################################################################


@_tool
def list_all_expense_categories_tool() -> List[str]:
    """Return the complete list of expense-category names stored in the DB.

    Returns:
        List[str]: Alphabetically-sorted list of category names.
    """
    return list_all_expense_categories()


@_tool
def search_expense_categories_tool(keyword: str) -> List[str]:
    """Search for expense categories whose name contains *keyword*.

    Args:
        keyword (str): Case-insensitive substring to look for, e.g. "data".

    Returns:
        List[str]: Matching category names (can be empty).
    """
    return search_expense_categories(keyword)


@_tool
def get_expense_id_tool(category: str) -> Optional[int]:
    """Translate a human-readable *category* into its internal primary key.

    Args:
        category (str): Exact category name as returned by the listing tools.

    Returns:
        Optional[int]: Numeric *expense_id* or ``None`` if not found.
    """
    return get_expense_id(category)


@_tool
def get_yoy_change_tool(expense_id: int, fiscal_year: int) -> Optional[float]:
    """Fetch the year-over-year change for the given expense and year.

    Args:
        expense_id (int): Internal identifier from ``get_expense_id_tool``.
        fiscal_year (int): The *later* year of the YoY pair (e.g. 2016).

    Returns:
        Optional[float]: Signed YoY change in millions, or ``None``.
    """
    return get_yoy_change(expense_id, fiscal_year)


@_tool
def get_amortization_years_tool(expense_id: int) -> int:
    """Number of years over which the specified expense is amortised.

    Args:
        expense_id (int): Primary-key ID for the expense category.

    Returns:
        int: Amortisation period in years (defaults to 1 if absent).
    """
    return get_amortization_years(expense_id)


# ---- Distraction / auxiliary tools (not required for the optimal plan) ---- #


@_tool
def list_random_metric_names_tool() -> List[str]:
    """Return names of miscellaneous business metrics (for distraction).

    Returns:
        List[str]: Metric names stored in the DB.
    """
    return list_random_metric_names()


@_tool
def get_random_metric_tool(name: str, year: int) -> Optional[float]:
    """Retrieve an arbitrary business metric value (irrelevant to the task).

    Args:
        name (str): Metric name from ``list_random_metric_names_tool``.
        year (int): Fiscal year.

    Returns:
        Optional[float]: Metric value or ``None`` if not available.
    """
    return get_random_metric(name, year)


# ---------------------------------------------------------------------------
# Helper – assemble the ToolCallingAgent wired up with the above tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a `ToolCallingAgent` with our domain tools.

    Args:
        model_name (str): Chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key or equivalent.
        api_base (Optional[str]): Alternative base URL for OpenAI-compatible API.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tool_objs: List[Tool] = [
        list_all_expense_categories_tool,
        search_expense_categories_tool,
        get_expense_id_tool,
        get_yoy_change_tool,
        get_amortization_years_tool,
        # distractions
        list_random_metric_names_tool,
        get_random_metric_tool,
    ]

    return ToolCallingAgent(
        model=model,
        tools=tool_objs,
        max_steps=12,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute tool-enabled LLM agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (may also come from env)")
    parser.add_argument("--api_base", default=None, help="OpenAI compatible base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate agent and run it
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # `result.output` holds the final answer

    # 3️⃣  Persist the *plain* answer
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # 4️⃣  Persist a JSON-serialisable verbose trace
    simplified_msgs = [
        {"role": m.role, "content": m.content} if hasattr(m, "role") else str(m) for m in result.messages
    ]
    verbose_payload = {
        "output": result.output,
        "messages": simplified_msgs,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()