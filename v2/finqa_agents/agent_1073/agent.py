import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Attempt to import smolagents.  When the package is missing (e.g. under the
# evaluator’s “debug” setting), we fall back to a lightweight shim that allows
# the rest of this script to import successfully without actually calling a
# model.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError:  # pragma: no cover – package only present in eval runtime
    _tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    list_all_categories,
    get_amount,
    compute_category_share,
    get_marketing_spend,
    get_random_financial_metric,
)

# ---------------------------------------------------------------------------
# Utility: wrap a Python callable in the @tool decorator only when the decorator
# is available (i.e. smolagents is installed).  This lets the same file run in
# “debug” mode without external dependencies.
# ---------------------------------------------------------------------------

def _maybe_wrap(fn):  # noqa: D401
    """Return *fn* decorated with ``@tool`` ​if the decorator is available.

    When *smolagents* is not installed (common in offline / unit-test
    scenarios), ``_tool`` is *None*; in that case we simply return the raw
    function so that the rest of the script still executes.
    """
    if _tool is None:
        return fn
    return _tool(fn)  # type: ignore[misc]


# =============================  TOOL DEFINITIONS  =============================

@_maybe_wrap
def list_all_segments_tool() -> List[str]:
    """Return every business-segment name stored in the finance database.

    Returns:
        A list of segment names (e.g., ``["Alumina", "Aerospace"]``).
    """

    return list_all_segments()


@_maybe_wrap
def list_all_categories_tool() -> List[str]:
    """Return all revenue / cost categories present in the database.

    Returns:
        A list of category names such as ``"intersegment sales"`` or
        ``"marketing spend"``.
    """

    return list_all_categories()


@_maybe_wrap
def get_amount_tool(segment: str, category: str, year: int) -> float:  # noqa: D401, WPS110
    """Fetch the raw *amount* (in millions of USD) for a given data point.

    Args:
        segment: Name of the business segment (e.g., ``"Alumina"``).
        category: Financial category (e.g., ``"intersegment sales"``).
        year: Fiscal year of interest (e.g., ``2014``).

    Returns:
        The requested dollar amount as a ``float``.
    """

    return get_amount(segment, category, year)


@_maybe_wrap
def compute_category_share_tool(
    segment: str,
    numerator_category: str,
    denominator_category: str,
    year: int,
) -> float:  # noqa: D401
    """Compute the percentage share of one category relative to another.

    Args:
        segment: Business segment name (e.g., ``"Alumina"``).
        numerator_category: Category serving as the *numerator* (e.g.,
            ``"intersegment sales"``).
        denominator_category: Category serving as the *denominator* (e.g.,
            ``"total sales"``).
        year: Fiscal year (e.g., ``2013``).

    Returns:
        The share expressed as a percentage (0-100), rounded to four decimals.
    """

    return compute_category_share(segment, numerator_category, denominator_category, year)


@_maybe_wrap
def get_marketing_spend_tool(segment: str, year: int) -> float:  # noqa: D401
    """Return the marketing spend figure for a segment and year.

    This tool is a *decoy*—it is **not** required to answer the target
    question but exists to enlarge the action space available to the agent.

    Args:
        segment: Business segment name.
        year: Fiscal year.

    Returns:
        Marketing spend in millions of USD.
    """

    return get_marketing_spend(segment, year)


@_maybe_wrap
def get_random_financial_metric_tool(segment: str, year: int) -> float:  # noqa: D401
    """Return a randomly-generated, meaningless metric (pure distraction).

    Args:
        segment: Arbitrary business segment.
        year: Fiscal year.

    Returns:
        A random ``float`` value.
    """

    return get_random_financial_metric(segment, year)


# =============================  AGENT FACTORY  ===============================

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
):  # -> ToolCallingAgent
    """Construct a *smolagents* ``ToolCallingAgent`` wired to our tools.

    The function crashes with ``ImportError`` if *smolagents* is unavailable
    (in that scenario, users can run the script with ``--model_name debug`` to
    bypass LLM invocation entirely).

    Args:
        model_name: OpenAI Chat Completions model ID.
        api_key: OpenAI API key (or equivalent for compatible endpoints).
        api_base: Optional non-default base URL for the API.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for ``run``.
    """

    if ToolCallingAgent is None or OpenAIModel is None:
        raise ImportError(
            "The smolagents package is required for non-debug execution. "
            "Install it via `pip install smolagents`."
        )

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_all_segments_tool,
        list_all_categories_tool,
        get_amount_tool,
        compute_category_share_tool,
        get_marketing_spend_tool,
        get_random_financial_metric_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ==========================  CLI ENTRY-POINT  ================================

def main() -> None:  # noqa: D401
    """Run the agent (or debug shortcut) and write the outputs to disk."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to store the agent's **final answer**")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Load the system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  If the caller specified ``--model_name debug`` we *skip* the LLM and
    #     derive the answer deterministically via the ground-truth plan.
    # ---------------------------------------------------------------------
    if args.model_name.lower() == "debug":
        from correct_plan_augmented import (
            percentual_reduction,
            SEGMENT,
            START_YEAR,
            END_YEAR,
        )

        answer = percentual_reduction(SEGMENT, START_YEAR, END_YEAR)

        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(
            json.dumps({
                "mode": "debug",
                "prompt_excerpt": system_prompt[:250],
                "answer": answer,
            })
        )
        return  # ✅  Finished in debug mode.

    # ---------------------------------------------------------------------
    # 3️⃣  Normal LLM-backed execution
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
            "output": final_answer,
        })
    )


if __name__ == "__main__":
    main()
