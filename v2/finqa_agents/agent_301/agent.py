import argparse
import json
from pathlib import Path
from typing import List, Optional

###############################################################################
# External dependencies – smolagents -----------------------------------------
###############################################################################
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation environment provides it
    raise ImportError(
        "The 'smolagents' package must be installed. Install with `pip install smolagents`."
    ) from exc

###############################################################################
# Domain-specific helpers imported from tools_augmented.py ---------------------
###############################################################################
from tools_augmented import (
    list_all_metric_names as _list_all_metric_names,
    list_aliases_for_metric as _list_aliases_for_metric,
    resolve_metric_alias as _resolve_metric_alias,
    list_available_years as _list_available_years,
    get_metric_value as _get_metric_value,
    calculate_percentage_change as _calculate_percentage_change,
    get_random_note as _get_random_note,
    sum_metric_over_year_range as _sum_metric_over_year_range,
)

###############################################################################
# 1️⃣  Wrap python functions as Tool objects usable by smolagents --------------
###############################################################################


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return every canonical metric name stored in the synthetic database."""

    return _list_all_metric_names()


@_make_tool
def list_aliases_for_metric_tool(metric_name: str) -> List[str]:
    """Return textual aliases for a canonical metric name.

    Args:
        metric_name: The canonical metric name (e.g. ``"loans reported"``).

    Returns:
        A list of strings, each being an alias for *metric_name*.
    """

    return _list_aliases_for_metric(metric_name)


@_make_tool
def resolve_metric_alias_tool(alias: str) -> str:
    """Convert an alias found in narrative text into its canonical metric name.

    Args:
        alias: The alias as it appears in text (e.g. ``"loans 2013 reported"``).

    Returns:
        The canonical metric name corresponding to *alias*.
    """

    return _resolve_metric_alias(alias)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every calendar year for which the database holds data (sorted)."""

    return _list_available_years()


@_make_tool
def get_metric_value_tool(metric_name: str, year: int) -> float:
    """Retrieve the numeric value (in millions) for a metric in a given year.

    Args:
        metric_name: Canonical metric name (e.g. ``"loans reported"``).
        year: Calendar year (e.g. ``2013``).

    Returns:
        The value stored in the DB expressed in millions of USD.
    """

    return _get_metric_value(metric_name, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float, rounding: str = "nearest") -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: Comparison numeric value.
        rounding: Either ``"nearest"`` (default – returns integer string with '%')
            or ``"exact"`` (returns float string with '%').

    Returns:
        The percentage change formatted as described above.
    """

    return _calculate_percentage_change(old_value, new_value, rounding=rounding)


# -----------------------------------------------------------------------------
# Distraction / supplementary tools (not needed for the optimal plan)
# -----------------------------------------------------------------------------


@_make_tool
def get_random_note_tool(year: int) -> str:
    """Return an arbitrary narrative note for *year* (purely distractive).

    Args:
        year: Calendar year for which to fetch a note.

    Returns:
        A single note string.
    """

    return _get_random_note(year)


@_make_tool
def sum_metric_over_year_range_tool(metric_name: str, start_year: int, end_year: int) -> float:
    """Sum a metric's values over a closed year range.

    Args:
        metric_name: Canonical metric name.
        start_year: First year in the range (inclusive).
        end_year: Final year in the range (inclusive).

    Returns:
        The cumulative value (in millions) for the metric across the range.
    """

    return _sum_metric_over_year_range(metric_name, start_year, end_year)


TOOLS = [
    list_all_metric_names_tool,
    list_aliases_for_metric_tool,
    resolve_metric_alias_tool,
    list_available_years_tool,
    get_metric_value_tool,
    calculate_percentage_change_tool,
    get_random_note_tool,
    sum_metric_over_year_range_tool,
]

###############################################################################
# 2️⃣  Factory to build a ToolCallingAgent ------------------------------------
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a ToolCallingAgent.

    A special ``model_name='mock'`` short-circuits LLM calls so automated tests
    can run without external API access.
    """

    # ------------------------------------------------------------------
    # Mock agent – deterministic computation with local tools
    # ------------------------------------------------------------------
    if model_name.lower() == "mock":

        class _MockAgent(ToolCallingAgent):  # type: ignore[misc]
            """Fake agent that directly calls tools to obtain the answer."""

            def __init__(self):
                super().__init__(tools=TOOLS, model=None)

            def run(self, _prompt: str):  # noqa: D401
                metric = resolve_metric_alias_tool("loans 2013 reported")
                v2012 = get_metric_value_tool(metric, 2012)
                v2013 = get_metric_value_tool(metric, 2013)
                ans = calculate_percentage_change_tool(v2012, v2013, rounding="nearest")
                # Fabricate the same structure returned by smolagents real runs
                Dummy = type("Dummy", (), {})  # noqa: N801
                dummy = Dummy()
                dummy.output = ans
                dummy.messages = []
                return dummy

        return _MockAgent()

    # ------------------------------------------------------------------
    # Normal path – real LLM
    # ------------------------------------------------------------------
    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=llm,
        tools=TOOLS,
        max_steps=15,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Helper – make ChatMessage objects JSON-serialisable --------------------
###############################################################################

def _serialise_messages(messages):
    serialisable = []
    for m in messages:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        serialisable.append({"role": role, "content": content}) if role else serialisable.append(str(m))
    return serialisable

###############################################################################
# 4️⃣  CLI entry-point --------------------------------------------------------
###############################################################################

def main():  # noqa: D401
    """Run the agent on the given system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the JPM wholesale-credit QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier or 'mock'")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")

    args = parser.parse_args()

    # 1. Read system prompt & instantiate agent
    system_prompt = Path(args.system_prompt_file).read_text()
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 2. Run agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3. Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": _serialise_messages(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
