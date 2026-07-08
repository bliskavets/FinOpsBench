import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_warranty_metric_names,
    get_metric_amount,
    calculate_percent_change,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Wrap the helpers with @tool – this exposes them to the LLM agent
# ---------------------------------------------------------------------------


@make_tool
def list_companies_tool() -> List[str]:
    """Return every company name present in the database.

    Returns:
        A list of company names ordered alphabetically.
    """

    return list_companies()


@make_tool
def list_warranty_metric_names_tool(company_name: str) -> List[str]:
    """List all warranty-category metric names for *company_name*.

    Args:
        company_name: Exact company name (e.g. "Masco Corporation").

    Returns:
        A list of metric identifiers classified as warranty-related for that
        company, ordered alphabetically.
    """

    return list_warranty_metric_names(company_name)


@make_tool
def get_metric_amount_tool(company_name: str, metric_name: str, year: int) -> float:
    """Retrieve the numeric amount for a (company, metric, year) triple.

    Args:
        company_name: Exact company name.
        metric_name:  Exact metric identifier (e.g. "accruals_for_warranties_issued").
        year:         Fiscal year (e.g. 2012).

    Returns:
        The amount as a floating-point value.
    """

    return get_metric_amount(company_name, metric_name, year)


@make_tool
def calculate_percent_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value*.

    Args:
        new_value: Value in the more recent period.
        old_value: Value in the earlier period (non-zero).

    Returns:
        Percentage change expressed as a plain float (e.g. 50.0 for 50 %).
    """

    return calculate_percent_change(new_value, old_value)


@make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* into a human-readable percentage string.

    Args:
        value:    Numeric percent value (e.g. 12.5).
        decimals: Number of decimal places to keep when *value* is not an int.

    Returns:
        A string such as "50%" or "12.5%".
    """

    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Build a ToolCallingAgent wired to the above tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tools = [
        list_companies_tool,
        list_warranty_metric_names_tool,
        get_metric_amount_tool,
        calculate_percent_change_tool,
        format_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,  # keep console output minimal in automated tests
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# JSON serialisation helper – converts arbitrary objects into JSON-safe forms
# ---------------------------------------------------------------------------

def _to_json_safe(obj: Any):
    """Best-effort conversion of *obj* into something json.dumps can handle."""

    # Primitive types – already JSON-serialisable
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj

    # Lists / tuples – recurse element-wise
    if isinstance(obj, (list, tuple)):
        return [_to_json_safe(x) for x in obj]

    # ChatMessage-like objects: expose role & content if present
    if hasattr(obj, "role") and hasattr(obj, "content"):
        return {"role": getattr(obj, "role"), "content": getattr(obj, "content")}

    # Generic objects – fall back to their string representation
    return str(obj)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model id (OpenAI chat)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist concise answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Serialise reasoning trace in a JSON-safe manner
    verbose_payload = {
        "output": result.output,
        "messages": _to_json_safe(getattr(result, "messages", None)),
        "steps_taken": _to_json_safe(getattr(result, "steps", None)),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
