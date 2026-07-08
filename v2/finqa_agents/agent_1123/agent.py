import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# ---------------------------------------------------------------------------
# Optional stubs so local static-analysis works even if *smolagents* is not
# installed.  The real evaluation environment will supply the library.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – the real environment has the package

    def _make_tool(fn):  # type: ignore
        return fn

    class ToolCallingAgent:  # type: ignore
        def __init__(self, *_, **__):
            pass

        def run(self, prompt: str):  # noqa: D401
            return type("_Dummy", (), {"output": "", "messages": []})()

    class OpenAIModel:  # type: ignore
        def __init__(self, *_, **__):
            pass

# ---------------------------------------------------------------------------
# Domain-specific logic – import the public functions from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    compute_percentage,
    get_capacity_by_refinery_id,
    get_major_products,
    list_refinery_ids_by_year,
    search_refineries,
    sum_numbers,
)

###############################################################################
# Tool wrappers – every function is decorated so that *smolagents* can        #
# understand its signature & docstring and automatically build a JSON schema. #
###############################################################################


@_make_tool
def search_refineries_tool(keyword: str) -> List[Dict[str, Union[int, str]]]:
    """Find refineries whose *full_location* contains the given **keyword**.

    Args:
        keyword: Substring used in a case-insensitive search (e.g. "Robinson" or
            "Illinois").

    Returns:
        A list of dictionaries.  Each dictionary has the keys:
            • ``refinery_id`` – integer ID of the refinery in the database.
            • ``full_location`` – full location string, e.g. "Robinson, Illinois".
    """

    return search_refineries(keyword)


@_make_tool
def list_refinery_ids_by_year_tool(year: int) -> List[int]:
    """List IDs of all refineries that have capacity data for **year**.

    Args:
        year: Calendar year of interest (e.g. ``2008``).

    Returns:
        A list of integer ``refinery_id`` values that possess capacity data for
        the specified year.
    """

    return list_refinery_ids_by_year(year)


@_make_tool
def get_capacity_by_refinery_id_tool(refinery_id: int, year: int) -> int:
    """Retrieve the refining capacity (kbpd) for a single refinery / year.

    Args:
        refinery_id: The unique integer ID of the refinery (as returned by
            ``search_refineries_tool`` or ``list_refinery_ids_by_year_tool``).
        year: Calendar year for which the capacity is requested (e.g. 2008).

    Returns:
        Crude-oil refining capacity expressed in *thousands of barrels per day*
        (kbpd) as an integer.
    """

    return get_capacity_by_refinery_id(refinery_id, year)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of a list of integers.

    Args:
        numbers: A list of integer values that should be added together.

    Returns:
        The integer sum of all numbers in the list.
    """

    return sum_numbers(numbers)


@_make_tool
def compute_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Convert **part / whole** into a percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio (must be non-zero).
        precision: Number of digits to appear after the decimal point in the
            resulting percentage string.  Defaults to ``1``.

    Returns:
        Percentage formatted as a string with the requested precision and a
        trailing percent sign, e.g. "20.1%".
    """

    return compute_percentage(part, whole, precision)


@_make_tool
def get_major_products_tool(keyword: str) -> List[str]:
    """List distinct products produced by refineries matching **keyword**.

    This is a *distractor* tool – it is not necessary for solving the core
    percentage question but is provided to enlarge the tool space.

    Args:
        keyword: Substring used to locate refineries (case-insensitive).

    Returns:
        A list of product names (strings) sorted alphabetically.
    """

    return get_major_products(keyword)


###############################################################################
# Helper that builds a fully configured *ToolCallingAgent*.                   #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the six wrapper tools defined above."""

    tools = [
        search_refineries_tool,
        list_refinery_ids_by_year_tool,
        get_capacity_by_refinery_id_tool,
        sum_numbers_tool,
        compute_percentage_tool,
        get_major_products_tool,  # intentionally included distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# Deterministic fallback – useful for unit tests without an external LLM.     #
###############################################################################

def _deterministic_answer() -> str:
    """Compute the expected answer via direct tool calls (no LLM)."""

    year = 2008
    robinson_id = search_refineries("Robinson")[0]["refinery_id"]
    total_capacity = sum_numbers(
        [get_capacity_by_refinery_id(rid, year) for rid in list_refinery_ids_by_year(year)]
    )
    robinson_capacity = get_capacity_by_refinery_id(robinson_id, year)
    return compute_percentage(robinson_capacity, total_capacity, precision=1)

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – conventional CLI entry-point
    """Run the agent (real LLM or deterministic mock) and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the refinery-capacity QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # Decide whether to invoke a real LLM or the deterministic shortcut.
    # ------------------------------------------------------------------
    if args.model_name.lower() == "mock":
        final_answer = _deterministic_answer()
        verbose_obj: Dict[str, Any] = {
            "mode": "mock",
            "reasoning": "Deterministic plan executed; no external LLM called.",
            "final_answer": final_answer,
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        final_answer = agent_result.output.strip()
        # Ensure messages are serialisable JSON-wise
        messages_ser = [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages]
        verbose_obj = {
            "mode": "llm",
            "messages": messages_ser,
            "final_answer": final_answer,
        }

    # ------------------------------------------------------------------
    # Persist results
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_obj, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
