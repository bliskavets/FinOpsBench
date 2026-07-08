import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the eval harness must have smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script." ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_quarter_id,
    translate_metric_name_to_code,
    get_metric_value,
    compute_percentage,
    list_all_metrics,
    list_metrics_by_category,
)

###############################################################################
# Wrapper helpers – we re-expose each low-level python function as a smolagents
# Tool.  The docstrings MUST contain complete *Args* / *Returns* sections so the
# library can automatically build a JSON schema for tool calling.
###############################################################################

@_tool
def lookup_quarter_id_tool(year: int, quarter: int) -> int:
    """Return the internal identifier that represents the given fiscal year / quarter.

    Args:
        year: Fiscal year (e.g., 2013).
        quarter: Fiscal quarter (1-4).

    Returns:
        Surrogate primary-key integer that uniquely identifies the requested
        year/quarter row inside the *quarters* table.
    """
    return lookup_quarter_id(year, quarter)


@_tool
def translate_metric_name_to_code_tool(metric_name: str) -> str:
    """Translate a human-readable metric label to its internal *metric_code*.

    Args:
        metric_name: Case-insensitive metric description such as
            "Operating Income" or "Sales and Service Revenues".

    Returns:
        The corresponding `metric_code` stored in the *metric_definitions* table
        (e.g., "OP_INC", "REV_SALES").
    """
    return translate_metric_name_to_code(metric_name)


@_tool
def get_metric_value_tool(metric_code: str, quarter_id: int) -> float:
    """Fetch the numeric value for *metric_code* in the specified *quarter*.

    Args:
        metric_code: Code of the metric obtained from
            `translate_metric_name_to_code_tool` (e.g., "REV_SALES").
        quarter_id: Surrogate quarter key obtained from `lookup_quarter_id_tool`.

    Returns:
        The metric value as a floating-point number (millions of USD).
    """
    return get_metric_value(metric_code, quarter_id)


@_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Express *numerator / denominator* as a percentage string.

    Args:
        numerator: Value to appear in the numerator.
        denominator: Value to appear in the denominator.
        decimals: Number of decimal places to include (default 1).

    Returns:
        Percentage formatted as a string with the requested precision, suffixed
        by the percent sign (e.g., "6.9%").
    """
    return compute_percentage(numerator, denominator, decimals)


# --------------------  Supplementary / distraction tools  --------------------

@_tool
def list_all_metrics_tool() -> List[str]:
    """Return a list of every metric_code defined in the database.

    Returns:
        A list of metric_code strings sorted alphabetically.  *Not necessary to
        answer the target question* but available if needed.
    """
    return list_all_metrics()


@_tool
def list_metrics_by_category_tool(category: str) -> List[str]:
    """Return metric_codes that belong to the supplied category.

    Args:
        category: Case-insensitive category label (e.g., "expense").

    Returns:
        List of metric_code strings that are tagged with the given category.
    """
    return list_metrics_by_category(category)


# ---------------------------------------------------------------------------
# Helper for building the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to the financial-analysis toolset."""

    tools: List[Tool] = [
        lookup_quarter_id_tool,
        translate_metric_name_to_code_tool,
        get_metric_value_tool,
        compute_percentage_tool,
        list_all_metrics_tool,
        list_metrics_by_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,           # more than enough for this task
        verbosity_level=20,     # surface reasoning & tool calls
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Parse CLI args, run the agent, and persist both succinct and verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the financial analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's full output & reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣ Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣ Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣ Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
