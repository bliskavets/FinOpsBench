import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _mk_tool
except ImportError as exc:  # pragma: no cover – the eval environment will have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it via:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (actual logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_metric_identifier,
    get_metric_canonical_name,
    list_metric_aliases,
    list_years_for_metric,
    get_annual_metric_amount,
    get_metric_category_name,
    list_metrics_in_category,
    get_quarterly_metric_average,
)

###############################################################################
# Tool wrappers – each has a fully-specified Google-style docstring so that
# smolagents can auto-generate an OpenAI JSON schema without errors.
###############################################################################


@_mk_tool
def resolve_metric_identifier_tool(name_or_alias: str) -> Optional[int]:
    """Return the internal ``metric_id`` associated with *name_or_alias*.

    Args:
        name_or_alias: Either the canonical metric name (e.g. "interest income")
            or any registered alias (e.g. "investment yield").  Matching is
            case-insensitive.

    Returns:
        The integer ``metric_id`` if a match is found, otherwise ``None``.
    """
    return resolve_metric_identifier(name_or_alias)


@_mk_tool
def get_metric_canonical_name_tool(metric_id: int) -> str:
    """Return the canonical text name for *metric_id*.

    Args:
        metric_id: Numerical identifier of the metric (as returned by
            ``resolve_metric_identifier_tool``).

    Returns:
        The canonical metric name stored in the database.
    """
    return get_metric_canonical_name(metric_id)


@_mk_tool
def list_metric_aliases_tool(metric_id: int) -> List[str]:
    """List every registered alias for the supplied *metric_id*.

    Args:
        metric_id: Numerical identifier of the metric.

    Returns:
        An alphabetically-sorted list of alias strings (may be empty).
    """
    return list_metric_aliases(metric_id)


@_mk_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """Return fiscal years that contain data for *metric_id*.

    Args:
        metric_id: Numerical identifier of the metric.

    Returns:
        An ascending list of fiscal year integers (e.g. ``[2006, 2007, 2008]``).
    """
    return list_years_for_metric(metric_id)


@_mk_tool
def get_annual_metric_amount_tool(metric_id: int, fiscal_year: int) -> int:
    """Return the annual amount for ``metric_id`` in ``fiscal_year``.

    Args:
        metric_id: Numerical identifier for the metric.
        fiscal_year: Four-digit fiscal year (e.g. 2007).

    Returns:
        The amount in *millions* of USD for that metric / year.
    """
    return get_annual_metric_amount(metric_id, fiscal_year)


@_mk_tool
def get_metric_category_name_tool(metric_id: int) -> str:
    """Return the high-level category to which *metric_id* belongs.

    Args:
        metric_id: Numerical identifier of the metric.

    Returns:
        The category name (e.g. "Investment Income").
    """
    return get_metric_category_name(metric_id)


@_mk_tool
def list_metrics_in_category_tool(category_name: str) -> List[str]:
    """List all metric names that belong to *category_name*.

    Args:
        category_name: Category label (case-insensitive).

    Returns:
        Alphabetically-sorted list of canonical metric names in that category.
    """
    return list_metrics_in_category(category_name)


@_mk_tool
def get_quarterly_metric_average_tool(metric_id: int, fiscal_year: int) -> float:
    """Return the average quarterly amount for *metric_id* in *fiscal_year*.

    Args:
        metric_id: Numerical identifier of the metric.
        fiscal_year: Fiscal year of interest.

    Returns:
        The arithmetic mean of the four quarterly figures (float, millions).
    """
    return get_quarterly_metric_average(metric_id, fiscal_year)


# ---------------------------------------------------------------------------
# Aggregate the Tool objects into the list supplied to the agent
# ---------------------------------------------------------------------------
TOOLS: List[Tool] = [
    resolve_metric_identifier_tool,
    get_metric_canonical_name_tool,
    list_metric_aliases_tool,
    list_years_for_metric_tool,
    get_annual_metric_amount_tool,
    get_metric_category_name_tool,
    list_metrics_in_category_tool,
    get_quarterly_metric_average_tool,
]


def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a **ToolCallingAgent** wired to our finance tools.

    Args:
        model_name: Identifier of the chat-completion model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key that the backend model might require.
        api_base: Alternative base URL for the model REST endpoint (optional).

    Returns:
        A configured ``ToolCallingAgent`` ready for use.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,          # generous upper bound
        verbosity_level=10,    # include tool call traces
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the agent on the provided system prompt and save outputs."""
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="Optional API key for the model backend")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the model backend")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer (plain text)")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Assemble a JSON-serialisable verbose payload (conversation + answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()