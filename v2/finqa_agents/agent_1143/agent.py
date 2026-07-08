import argparse
import json
from pathlib import Path
from typing import List, Tuple, Any, Optional

from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# smolagents imports (tool decorator + agent class)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation runner must have smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with\n        `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_codes,
    search_metrics_by_keyword,
    get_metric_metadata,
    get_metric_value,
    compute_absolute_difference,
)

# ════════════════════════════════════════════════════════════════════════════
#  Wrap helpers with the @tool decorator.  The smolagents JSON-schema generator
#  expects **Google-style** docstrings that explicitly list *every* argument.
# ════════════════════════════════════════════════════════════════════════════


@_make_tool
def list_all_metric_codes_tool() -> List[str]:
    """Return *all* available ``metric_code`` identifiers.

    Returns:
        List[str]: Every value in the ``metric_code`` column of the ``metrics``
        table, sorted alphabetically.
    """

    return list_all_metric_codes()


@_make_tool
def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Search the metric catalogue for descriptions containing a keyword.

    Args:
        keyword (str): Case-insensitive keyword to search for inside the
            *description* column of the ``metrics`` table.

    Returns:
        List[str]: ``metric_code`` identifiers whose descriptions match the
        supplied keyword.
    """

    return search_metrics_by_keyword(keyword)


@_make_tool
def get_metric_metadata_tool(metric_code: str) -> Tuple[str, str]:
    """Retrieve human-readable metadata for a given metric.

    Args:
        metric_code (str): Internal identifier of the metric (e.g.
            ``"REMARKETING_SUPPORT"``).

    Returns:
        Tuple[str, str]: A tuple ``(description, unit)`` describing the metric.
    """

    return get_metric_metadata(metric_code)


@_make_tool
def get_metric_value_tool(metric_code: str, year: int) -> float:
    """Return the stored numeric value for *metric_code* in *year*.

    Args:
        metric_code (str): Internal identifier, e.g. ``"REMARKETING_SUPPORT"``.
        year (int): Four-digit fiscal year (e.g. *2013*).

    Returns:
        float: The value exactly as recorded in the database.  Consumers are
        responsible for interpreting its unit.
    """

    return get_metric_value(metric_code, year)


@_make_tool
def compute_absolute_difference_tool(a: float, b: float) -> float:
    """Compute ``|a − b|``.

    Args:
        a (float): First numeric value.
        b (float): Second numeric value.

    Returns:
        float: The absolute difference between *a* and *b*.
    """

    return compute_absolute_difference(a, b)


# ════════════════════════════════════════════════════════════════════════════
#              Utility to assemble the ToolCallingAgent instance
# ════════════════════════════════════════════════════════════════════════════

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a smolagents ``ToolCallingAgent`` wired to our tools.

    Args:
        model_name (str, optional): OpenAI chat-model name. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): API key for the provider.
        api_base (str, optional): Optional custom base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tool_registry = [
        list_all_metric_codes_tool,
        search_metrics_by_keyword_tool,
        get_metric_metadata_tool,
        get_metric_value_tool,
        compute_absolute_difference_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=20,  # Higher number ➞ more verbose logging
        return_full_result=True,
    )
    return agent


# ════════════════════════════════════════════════════════════════════════════
#                                CLI driver
# ════════════════════════════════════════════════════════════════════════════

def main() -> None:  # noqa: D401 – simple runner
    """Execute the agent given a system prompt and persist results."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning trace and tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)  # smolagents.AgentRunResult
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: dict[str, Any] = {
        "output": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
