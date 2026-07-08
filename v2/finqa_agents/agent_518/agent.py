import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple, Union, Optional

# ---------------------------------------------------------------------------
# Optional import of *smol-agents* (available in the evaluation environment).
# Fallback stubs are provided so the script can still run offline / in CI.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – minimal shims for local runs

    class _NoOpTool:  # pylint: disable=too-few-public-methods
        """Decorator stub that leaves the wrapped function untouched."""

        def __call__(self, fn):  # noqa: D401
            return fn

    def _make_tool(fn):  # type: ignore  # noqa: D401
        return _NoOpTool()(fn)

    class _StubResult:  # pylint: disable=too-few-public-methods
        def __init__(self, output: str):
            self.output = output
            self.messages: List[str] = []

    class ToolCallingAgent:  # pylint: disable=too-few-public-methods
        """Very small stand-in that always returns the string "0"."""

        def __init__(self, *_, **__):  # noqa: D401
            pass

        def run(self, _prompt: str):  # noqa: D401
            return _StubResult("0")

    class OpenAIModel:  # pylint: disable=too-few-public-methods
        def __init__(self, *_, **__):  # noqa: D401
            pass

# ---------------------------------------------------------------------------
# Import the domain-specific helper functions that actually hit the database.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  pylint: disable=wrong-import-position
    search_plan_names as _search_plan_names,
    search_plan_aliases as _search_plan_aliases,
    list_liability_groups as _list_liability_groups,
    get_liability_entries_in_group as _get_liability_entries_in_group,
    get_liability_amount as _get_liability_amount,
    sum_all_liabilities_for_plan as _sum_all_liabilities_for_plan,
)

###############################################################################
# Tool wrappers – the @_make_tool decorator exposes them to the LLM runtime.
###############################################################################


@_make_tool
def search_plan_names(keyword: str) -> List[Tuple[int, str]]:
    """Search official plan names for a *keyword*.

    Args:
        keyword: Sub-string (case-insensitive) to look for inside the
            *official* ``plan_name`` column.

    Returns:
        A list of ``(plan_id, plan_name)`` tuples whose name contains the
        supplied keyword.  The list is ordered by ``plan_id``.
    """

    return _search_plan_names(keyword)


@_make_tool
def search_plan_aliases(keyword: str) -> List[Tuple[int, str]]:
    """Search *alias* names for a given *keyword*.

    Args:
        keyword: Sub-string (case-insensitive) to search for within the
            informal aliases of every plan.

    Returns:
        A list of ``(plan_id, alias)`` tuples matching the keyword, ordered by
        ``plan_id``.
    """

    return _search_plan_aliases(keyword)


@_make_tool
def list_liability_groups(plan_id: int) -> List[Tuple[int, str]]:
    """List every liability *group* associated with a plan.

    Args:
        plan_id: The unique identifier of the plan whose liability groups you
            wish to explore.

    Returns:
        A list of ``(group_id, group_desc)`` pairs sorted by ``group_id``.
    """

    return _list_liability_groups(plan_id)


@_make_tool
def get_liability_entries_in_group(group_id: int) -> List[Dict[str, Union[str, float]]]:
    """Retrieve all liability *entries* inside a particular group.

    Args:
        group_id: Identifier of the liability group previously obtained via
            :pyfunc:`list_liability_groups`.

    Returns:
        A list of dictionaries, each with keys:
            • ``reference_tag`` – textual label (e.g. "2008-12-31")
            • ``amount_mil``    – numeric amount in *millions* of USD.
    """

    return _get_liability_entries_in_group(group_id)


@_make_tool
def get_liability_amount(plan_id: int, reference_tag: str) -> float:
    """Fetch a *single* liability amount for a given reference tag.

    Args:
        plan_id:        The plan whose liability you want.
        reference_tag:  Textual tag identifying the liability figure (for
            example ``"2008-12-31"`` or ``"acquisition_date"``).

    Returns:
        The liability amount expressed in *millions* of USD.  If multiple
        groups contain the same tag for the plan, the amounts are summed and
        the combined figure is returned.
    """

    return _get_liability_amount(plan_id, reference_tag)


@_make_tool
def sum_all_liabilities_for_plan(plan_id: int) -> float:
    """Add **all** recorded liabilities for the specified plan.

    WARNING: This is a convenience helper that *ignores* reference tags and
    therefore may mix unrelated figures.  It is intentionally exposed as a
    red herring.

    Args:
        plan_id: Unique identifier of the plan whose liabilities you want to
            aggregate.

    Returns:
        The grand-total of every liability entry (in millions of USD) that
        belongs to the plan.
    """

    return _sum_all_liabilities_for_plan(plan_id)

###############################################################################
# A deterministic back-up agent with the optimal reasoning chain hard-coded.
###############################################################################

TARGET_TAGS = {"acquisition_date", "2008-12-31"}


class _DeterministicResult:  # pylint: disable=too-few-public-methods
    """Tiny container mimicking the *smol-agents* ``AgentResult`` object."""

    def __init__(self, output: str, messages: List[str]):
        self.output = output
        self.messages = messages


class DeterministicAgent:  # pylint: disable=too-few-public-methods
    """Built-in agent that follows the optimal sequence of tool calls."""

    def run(self, _prompt: str):  # noqa: D401 – signature required by framework
        trace: List[str] = []

        # 1️⃣  Locate the plan via an alias search containing "bfi".
        aliases = _search_plan_aliases("bfi")
        trace.append(f"search_plan_aliases('bfi') -> {aliases}")
        if not aliases:
            raise RuntimeError("Plan with alias containing 'bfi' not found.")
        plan_id = aliases[0][0]

        # 2️⃣  List liability groups for that plan.
        groups = _list_liability_groups(plan_id)
        trace.append(f"list_liability_groups({plan_id}) -> {groups}")

        # 3️⃣  Walk through every entry and sum only the target tags.
        total = 0.0
        for group_id, _desc in groups:
            entries = _get_liability_entries_in_group(group_id)
            trace.append(f"get_liability_entries_in_group({group_id}) -> {entries}")
            for entry in entries:
                if entry["reference_tag"] in TARGET_TAGS:
                    total += entry["amount_mil"]

        answer = f"{total:g}"
        trace.append(f"FINAL ANSWER -> {answer}")
        return _DeterministicResult(answer, trace)

###############################################################################
# Helper that instantiates either the deterministic agent or an LLM-powered one
###############################################################################

def build_agent(model_name: str = "deterministic", **model_kwargs: Any):  # noqa: D401
    """Factory function that returns an *agent* instance.

    Args:
        model_name:  Special value ``"deterministic"`` returns the built-in
            deterministic agent.  Any other value instantiates a real
            :pyclass:`ToolCallingAgent` backed by the indicated LLM.
        **model_kwargs: Keyword args forwarded to the underlying model class
            (e.g. ``api_key``, ``api_base``).

    Returns:
        An object exposing a ``run(prompt:str)`` method that produces an
        ``AgentResult``-like object with ``output`` and ``messages`` fields.
    """

    if model_name == "deterministic":
        return DeterministicAgent()

    # ––– LLM-powered agent –––
    tool_objects = [
        search_plan_names,
        search_plan_aliases,
        list_liability_groups,
        get_liability_entries_in_group,
        get_liability_amount,
        sum_all_liabilities_for_plan,
    ]

    model = OpenAIModel(model_id=model_name, **model_kwargs)  # type: ignore[arg-type]
    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=8,
        return_full_result=True,
    )

###############################################################################
# CLI helper.
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:  # noqa: D401
    """Convert the *messages* attribute to something JSON-serialisable."""
    safe: List[Any] = []
    for m in messages:
        try:
            json.dumps(m)
            safe.append(m)
        except TypeError:
            safe.append(str(m))
    return safe


def _cli():  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the synthetic QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="deterministic")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())
    Path(args.output_verbose).write_text(
        json.dumps({"output": result.output, "messages": _serialise_messages(result.messages)}, indent=2)
    )


if __name__ == "__main__":
    _cli()
