import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:
    raise ImportError(
        "The `smolagents` package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Make sure the SQLite DB exists – build it on-the-fly if missing
# ---------------------------------------------------------------------------
_DB_FILE = "synthetic_finance.db"
if not Path(_DB_FILE).exists():
    # Lazily create the DB by invoking the generator script in a subprocess.
    import subprocess, sys

    gen_script = Path(__file__).with_name("synthetic_db_generator_augmented.py")
    subprocess.run([sys.executable, str(gen_script), "--output", _DB_FILE], check=True)

# ---------------------------------------------------------------------------
# Domain-specific functions imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402, after DB is ensured
    list_all_entities,
    list_report_dates,
    get_peer_group_name_for,
    get_cumulative_value_on_date,
    get_entity_return_series,
    calc_percent_change_for_period,
    difference_between_returns,
    get_entities_by_category,
    average_return_for_category,
)

# ---------------------------------------------------------------------------
# Wrap every tool function with a smolagents @tool decorator.  All signatures
# MUST carry explicit return-type hints (requirement enforced by smolagents).
# ---------------------------------------------------------------------------


@make_tool
def list_all_entities_tool() -> List[str]:
    """Return the names of every entity tracked in the database.

    Returns:
        List of entity names as lower-case strings.
    """
    return list_all_entities()


@make_tool
def list_report_dates_tool() -> List[str]:
    """Return all fiscal year-end report dates stored in the database.

    Returns:
        List of date strings in ISO format (YYYY-MM-DD).
    """
    return list_report_dates()


@make_tool
def get_peer_group_name_for_tool(entity_name: str) -> str:
    """Return the peer-group entity name linked to a company.

    Args:
        entity_name: Company name whose peer group is requested.

    Returns:
        The peer-group entity name.
    """
    return get_peer_group_name_for(entity_name)


@make_tool
def get_cumulative_value_on_date_tool(entity_name: str, report_date: str) -> float:
    """Return the cumulative-return dollar value for an entity on a date.

    Args:
        entity_name: Company/entity name (case-insensitive).
        report_date: Fiscal year-end date (YYYY-MM-DD).

    Returns:
        Dollar amount representing cumulative return.
    """
    return get_cumulative_value_on_date(entity_name, report_date)


@make_tool
def get_entity_return_series_tool(entity_name: str) -> Dict[str, float]:
    """Return the full mapping {date → value} for a company.

    Args:
        entity_name: Company/entity name (case-insensitive).

    Returns:
        Dictionary mapping ISO date strings to cumulative-return dollar values.
    """
    return get_entity_return_series(entity_name)


@make_tool
def calc_percent_change_for_period_tool(start_value: float, end_value: float) -> int:
    """Compute rounded integer percent change between two dollar values.

    Args:
        start_value: Value at period start.
        end_value:   Value at period end.

    Returns:
        Whole-number percent change (negative or positive).
    """
    return calc_percent_change_for_period(start_value, end_value)


@make_tool
def difference_between_returns_tool(return_a: float, return_b: float) -> int:
    """Return the arithmetic difference `return_a − return_b`.

    Args:
        return_a: First percentage return.
        return_b: Second percentage return to subtract.

    Returns:
        Difference expressed as an integer percentage.
    """
    return difference_between_returns(return_a, return_b)

# -------------------------- supplementary / distractor tools --------------------------


@make_tool
def get_entities_by_category_tool(category: str) -> List[str]:
    """List all entity names that belong to the given *category* label.

    Args:
        category: Category label (e.g., "automotive").

    Returns:
        List of entity names in that category (may be empty).
    """
    return get_entities_by_category(category)


@make_tool
def average_return_for_category_tool(category: str, start_date: str, end_date: str) -> float:
    """Compute the average percentage return for all entities in a category.

    Args:
        category:   Category label (case-insensitive).
        start_date: Starting ISO date.
        end_date:   Ending ISO date.

    Returns:
        Average percent change (rounded to 1 decimal place).
    """
    return average_return_for_category(category, start_date, end_date)


# ---------------------------------------------------------------------------
# Helper – create the ToolCallingAgent wired to the wrappers
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Build and return a configured smolagents ToolCallingAgent.

    Args:
        model_name: Chat-model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (may be None).
        api_base:   Optional custom API base URL.

    Returns:
        A ToolCallingAgent instance ready to run.
    """
    tools = [
        list_all_entities_tool,
        list_report_dates_tool,
        get_peer_group_name_for_tool,
        get_cumulative_value_on_date_tool,
        get_entity_return_series_tool,
        calc_percent_change_for_period_tool,
        difference_between_returns_tool,
        get_entities_by_category_tool,
        average_return_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    """Run the agent with a system prompt and save the answer & trace."""

    parser = argparse.ArgumentParser(description="Run the financial Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with detailed reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # smolagents returns an object that holds .output and .messages
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip(), encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": final_answer.strip(),
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in getattr(result, "messages", [])
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()