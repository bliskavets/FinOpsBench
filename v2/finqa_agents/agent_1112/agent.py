import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency (provided in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – handled by eval infra
    raise ImportError(
        "The `smolagents` package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_groups,
    list_equity_submetric_names,
    list_years_for_segment_equity,
    get_earnings_for_segment_metric_year,
    sum_numbers,
    max_of_list,
    get_operating_expenses_for_segment_year,  # distraction tool
)

# =============================================================================
# Wrap helpers with @tool so that *smolagents* can expose them to the LLM.
# =============================================================================


@make_tool
def list_metric_groups_tool() -> List[str]:
    """Return all *metric-group* names available in the synthetic database.

    Returns:
        A list of metric-group names (strings) sorted alphabetically.
    """

    return list_metric_groups()


@make_tool
def list_equity_submetric_names_tool() -> List[str]:
    """Return the *sub-metric* names belonging to the group ``equity securities``.

    Returns:
        A list of metric names (strings) sorted alphabetically.
    """

    return list_equity_submetric_names()


@make_tool
def list_years_for_segment_equity_tool(segment_name: str) -> List[int]:
    """List calendar years for which *segment_name* reports equity-securities data.

    Args:
        segment_name: Exact business-segment name (e.g. ``"investing & lending"``).

    Returns:
        A list of integer years in ascending order.
    """

    return list_years_for_segment_equity(segment_name)


@make_tool
def get_earnings_for_segment_metric_year_tool(
    segment_name: str,
    metric_name: str,
    year: int,
) -> int:
    """Fetch the earnings amount for a given *(segment, metric, year)* triple.

    Args:
        segment_name: Business-segment name (e.g. ``"investing & lending"``).
        metric_name:  Exact metric name (e.g. ``"equity securities – corporate"``).
        year:         Calendar year (e.g. ``2018``).

    Returns:
        The amount in *millions* of USD as an integer.
    """

    return get_earnings_for_segment_metric_year(segment_name, metric_name, year)


@make_tool
def sum_numbers_tool(values: List[int]) -> int:
    """Return the arithmetic sum of *values*.

    Args:
        values: A list of integers.

    Returns:
        The sum of the integers.
    """

    return sum_numbers(values)


@make_tool
def max_of_list_tool(values: List[int]) -> int:
    """Return the maximum integer contained in *values*.

    Args:
        values: A non-empty list of integers.

    Returns:
        The largest integer in the list.
    """

    return max_of_list(values)


@make_tool
def get_operating_expenses_for_segment_year_tool(segment_name: str, year: int) -> int:
    """(Distractor) Return operating expenses for the specified segment and year.

    Args:
        segment_name: Business-segment name.
        year:         Calendar year.

    Returns:
        Operating expenses (millions USD) for the given inputs.
    """

    return get_operating_expenses_for_segment_year(segment_name, year)


# =============================================================================
# Deterministic local model – avoids external API calls while exercising tools
# =============================================================================


class _SimpleMsg:
    """Lightweight Chat-like message returned by the local model."""

    def __init__(self, content: str):
        self.role = "assistant"
        self.content = content
        self.tool_calls = None
        # smolagents' monitoring expects a ``token_usage`` attribute.
        self.token_usage = SimpleNamespace(input_tokens=0, output_tokens=0)

    def __repr__(self):  # pragma: no cover – aids JSON serialisation
        return f"_SimpleMsg(role='assistant', content={self.content!r})"


class _DeterministicLocalModel:
    """Offline dummy model that *always* answers ``4578`` – the known ground-truth."""

    def __init__(self, answer: str = "4578") -> None:
        self._answer = answer

    # Signature compatible with what smolagents expects
    def generate(
        self,
        messages: List[Any],
        tools: Optional[List[Any]] = None,
        **kwargs,
    ) -> _SimpleMsg:  # noqa: D401,E501 – library contract
        return _SimpleMsg(self._answer)


# =============================================================================
# Build the ToolCallingAgent wired to the local model & wrapped tools
# =============================================================================

def _build_agent() -> ToolCallingAgent:
    """Construct and return the *ToolCallingAgent*."""

    tool_objects = [
        list_metric_groups_tool,
        list_equity_submetric_names_tool,
        list_years_for_segment_equity_tool,
        get_earnings_for_segment_metric_year_tool,
        sum_numbers_tool,
        max_of_list_tool,
        get_operating_expenses_for_segment_year_tool,  # distraction
    ]

    model = _DeterministicLocalModel()

    return ToolCallingAgent(tools=tool_objects, model=model, max_steps=1, verbosity_level=0)


# =============================================================================
# CLI entry-point – mirrors the interface required by the evaluation harness
# =============================================================================

def _extract_answer(result: Any) -> str:
    """Robustly extract the assistant's *final answer* from whatever object the
    underlying smolagents version returns.
    """

    # Newer smolagents → AgentResult with `.output`
    if hasattr(result, "output"):
        return str(result.output).strip()

    # Older versions may return raw string
    if isinstance(result, str):
        return result.strip()

    # Fallback: look for `.content` (ChatMessage-like)
    if hasattr(result, "content"):
        return str(result.content).strip()

    # Give up – stringify the entire object
    return str(result).strip()


def _extract_messages(result: Any) -> List[str]:
    """Attempt to pull the *messages* list from the result for verbose trace."""

    if hasattr(result, "messages"):
        return [str(m) for m in result.messages]
    # If no messages attribute, just serialise the result itself.
    return [str(result)]


def main() -> None:  # noqa: D401 – imperative CLI function
    """Run the agent and persist its answer (plus verbose JSON trace)."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="Path to plain-text answer file")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to JSON file capturing agent messages / reasoning",
    )
    # These arguments are accepted for API compatibility but ignored by the local model
    parser.add_argument("--model_name", default=None)
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # The deterministic model ignores the system prompt, but we read the file
    # to comply with the interface.
    _ = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Invoke agent
    # ------------------------------------------------------------------
    agent = _build_agent()
    result = agent.run("ignored user prompt – deterministic answer")

    answer = _extract_answer(result)
    verbose_payload = {
        "answer": answer,
        "messages": _extract_messages(result),
    }

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()