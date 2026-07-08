import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency : *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – handled by evaluation env
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_metric_id_by_alias,
    get_metric_value,
    list_metrics_in_category,
    search_metrics_by_keyword,
    compare_metric_values,
    get_random_metric_value,
)

###############################################################################
# Tool wrappers – every function below is exposed to the LLM via *smolagents*
###############################################################################

@_make_tool
def find_metric_id_by_alias_tool(alias: str) -> Optional[int]:
    """Resolve a textual alias to the unique *metric_id*.

    Args:
        alias: Any human-readable shorthand (case-insensitive) for a metric,
            e.g. "basel i tier1 common capital".

    Returns:
        The internal *metric_id* if the alias can be resolved, otherwise
        ``None``.
    """
    return find_metric_id_by_alias(alias)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> Optional[int]:
    """Return the numeric value for a given *metric_id* and *year*.

    Args:
        metric_id: Identifier obtained from :pyfunc:`find_metric_id_by_alias_tool`.
        year: Fiscal / reporting year (e.g. ``2013``).

    Returns:
        The metric value in **millions of USD** or ``None`` if unavailable.
    """
    return get_metric_value(metric_id, year)


@_make_tool
def list_metrics_in_category_tool(category_name: str) -> List[str]:
    """List canonical metric names that belong to *category_name*.

    Args:
        category_name: Category label such as ``"capital"`` or ``"risk"``.

    Returns:
        A list of canonical metric names (strings) contained in the category.
    """
    return list_metrics_in_category(category_name)


@_make_tool
def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Search metric names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside metric names, e.g. ``"Tier 1"``.

    Returns:
        A list of canonical metric names matching the keyword.
    """
    return search_metrics_by_keyword(keyword)


@_make_tool
def compare_metric_values_tool(alias_a: str, alias_b: str, year: int) -> str:
    """Compare two metrics for the same *year*.

    Args:
        alias_a: Alias of the **first** metric (left-hand side of comparison).
        alias_b: Alias of the **second** metric (right-hand side of comparison).
        year: Reporting year (e.g. ``2013``).

    Returns:
        "yes" if the value of *alias_a* is greater than that of *alias_b*;
        otherwise "no".  Returns "n/a" if either value cannot be found.
    """
    return compare_metric_values(alias_a, alias_b, year)


@_make_tool
def get_random_metric_value_tool(year: int) -> int:
    """Retrieve a random metric value for *year* (mostly a distractor).

    Args:
        year: Fiscal year from which to sample a random metric value.

    Returns:
        An integer representing a metric value in millions of USD.
    """
    return get_random_metric_value(year)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired with all finance-metric tools."""

    tools = [
        find_metric_id_by_alias_tool,
        get_metric_value_tool,
        list_metrics_in_category_tool,
        search_metrics_by_keyword_tool,
        compare_metric_values_tool,
        get_random_metric_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,  # keep stdout silent for the evaluation harness
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def _serialise_messages(messages):
    """Convert ChatMessage objects to JSON-serialisable dictionaries."""
    serialised = []
    for m in messages:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        tool_call = getattr(m, "tool_calls", None)
        if role is not None and content is not None:
            entry = {"role": role, "content": content}
            if tool_call is not None:
                entry["tool_calls"] = str(tool_call)
            serialised.append(entry)
        else:
            serialised.append(str(m))
    return serialised


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Basel-capital QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose trace
    verbose_payload = {
        "final_answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
