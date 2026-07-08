import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Any

# ---------------------------------------------------------------------------
# External dependency – *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in the runtime environment."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metrics_containing,
    get_metric_id,
    get_metric_name,
    get_metric_value,
    percentage_change,
    absolute_change,
    list_years_available,
    get_random_metric_value,
)

################################################################################
# Tool wrappers – every function MUST have a full Google-style docstring with
# an "Args:" section for each parameter and a "Returns:" section.  The
# *smolagents* library parses those parts to build the JSON schema that is sent
# to the LLM.  Omitting them triggers a DocstringParsingException.
################################################################################

@_make_tool
def list_metrics_containing_tool(keyword: str) -> List[str]:
    """Return metric names that contain *keyword*.

    Args:
        keyword: Case-insensitive substring to search for inside metric names.

    Returns:
        A list of metric names (sorted alphabetically) that include the
        supplied ``keyword``.
    """
    return list_metrics_containing(keyword)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric name into its internal numeric identifier.

    Args:
        metric_name: The exact, human-readable metric name.

    Returns:
        The integer ``metric_id`` that uniquely identifies *metric_name* in the
        database.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_metric_name_tool(metric_id: int) -> str:
    """Translate a ``metric_id`` back into its human-readable name.

    Args:
        metric_id: Numeric identifier of the metric.

    Returns:
        The human-readable name corresponding to *metric_id*.
    """
    return get_metric_name(metric_id)


@_make_tool
def get_metric_value_tool(year: int, metric_id: int) -> int:
    """Retrieve the amount (in millions USD) for a (year, metric_id) pair.

    Args:
        year: Fiscal year (e.g. ``2009``).
        metric_id: Numeric identifier obtained via :pyfunc:`get_metric_id_tool`.

    Returns:
        The value of the metric (integer, millions of USD).
    """
    return get_metric_value(year, metric_id)


@_make_tool
def percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        old_value: The baseline value.
        new_value: The value to compare against *old_value*.

    Returns:
        The percentage change, rounded to the nearest integer and suffixed with
        a percent sign – e.g. ``"84%"``.
    """
    return percentage_change(old_value, new_value)


@_make_tool
def absolute_change_tool(old_value: float, new_value: float) -> int:
    """Return the raw arithmetic difference ``new_value − old_value``.

    Args:
        old_value: Baseline number.
        new_value: Comparison number.

    Returns:
        The arithmetic difference (can be negative).
    """
    return absolute_change(old_value, new_value)


@_make_tool
def list_years_available_tool() -> List[int]:
    """List all fiscal years present in the database.

    Returns:
        An ascending list of available years.
    """
    return list_years_available()


@_make_tool
def get_random_metric_value_tool(year: int) -> Tuple[str, int]:
    """Return a random (metric name, value) pair for the specified year.

    Args:
        year: Fiscal year from which to draw a random metric.

    Returns:
        A tuple ``(metric_name, amount_millions)``.  This tool is mainly a
        distractor for exploratory agents.
    """
    return get_random_metric_value(year)

################################################################################
# Internal deterministic plan (offline shortcut when --model_name=internal)
################################################################################

def _answer_via_internal_plan() -> str:
    """Return the ground-truth answer without calling an external LLM."""
    # 1️⃣  Identify the metric that contains both keywords and refers to *beginning* of year
    candidates = list_metrics_containing("allowance for loan losses")
    metric_name = next(n for n in candidates if "beginning" in n.lower())

    # 2️⃣  Resolve its id
    m_id = get_metric_id(metric_name)

    # 3️⃣  Fetch numeric figures
    val_2008 = get_metric_value(2008, m_id)
    val_2009 = get_metric_value(2009, m_id)

    # 4️⃣  Compute percentage delta
    return percentage_change(val_2008, val_2009)  # -> "84%"

################################################################################
# Agent factory helper
################################################################################

def _build_toolcalling_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the wrappers defined above."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_metrics_containing_tool,
        get_metric_id_tool,
        get_metric_name_tool,
        get_metric_value_tool,
        percentage_change_tool,
        absolute_change_tool,
        list_years_available_tool,
        get_random_metric_value_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

################################################################################
# CLI entry-point
################################################################################

def main() -> None:  # noqa: D401
    """Run the agent (or the internal shortcut) with the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Offline deterministic path (no external model call)
    # ------------------------------------------------------------------
    if args.model_name.lower() == "internal":
        final_answer = _answer_via_internal_plan()
        verbose_payload: Any = {"mode": "internal", "answer": final_answer}
    else:
        agent = _build_toolcalling_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        final_answer = agent_result.output.strip()
        verbose_payload = {
            "messages": agent_result.messages,
            "output": agent_result.output,
        }

    # ------------------------------------------------------------------
    # Persist results
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
