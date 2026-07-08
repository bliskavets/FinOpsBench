import argparse
import json
from pathlib import Path
from typing import List, Optional

###############################################################################
# agent.py (fixed)
# ---------------
# This is the single authoritative agent implementation for the environment.
# The previous version crashed because the docstrings of the wrapped tools did
# *not* include a description line for every parameter – a requirement of the
# `smolagents` JSON-schema generator.  All docstrings have been rewritten to
# the Google style ("Args:" / "Returns:") which the library parses without
# issues.
###############################################################################

# ---------------------------------------------------------------------------
# Built-in deterministic path (used when --model_name mock)
# ---------------------------------------------------------------------------

def _compute_answer_with_internal_logic() -> str:
    """Compute the gold answer deterministically using the public tools.

    Returns:
        The final answer string, e.g. ``"yes , 38.2%"``.
    """

    from tools_augmented import (
        get_segment_id_by_name,
        get_segment_net_sales,
        get_segment_share_fraction,
        multiply_numbers,
        percentage_change,
    )

    seg_id = get_segment_id_by_name("Enterprise Mobility Solutions")
    seg_sales_2007 = get_segment_net_sales(seg_id, 2007)
    seg_sales_2009 = get_segment_net_sales(seg_id, 2009)
    share_2007 = get_segment_share_fraction(seg_id, 2007)
    share_2009 = get_segment_share_fraction(seg_id, 2009)

    cons_2007 = multiply_numbers(seg_sales_2007, share_2007)
    cons_2009 = multiply_numbers(seg_sales_2009, share_2009)

    growth_pct = percentage_change(cons_2007, cons_2009)
    answer = f"{'yes' if growth_pct > 0 else 'no'} , {round(growth_pct, 1)}%"
    return answer


# ---------------------------------------------------------------------------
# Real LLM execution path (uses smolagents)
# ---------------------------------------------------------------------------

def _build_and_run_agent(
    system_prompt: str,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> str:
    """Create a *smolagents* ToolCallingAgent, run it and return its answer.

    Args:
        system_prompt: The full system prompt string given to the model.
        model_name: The chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key or ``None`` if configured through env-vars.
        api_base: Custom base URL for the OpenAI endpoint, if any.

    Returns:
        The agent’s final textual answer.
    """

    try:
        from smolagents.tools import tool as _tool
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
    except ImportError as e:  # pragma: no cover
        raise ImportError(
            "The 'smolagents' package is required. Install it via 'pip install smolagents'."
        ) from e

    import tools_augmented as t

    # ------------------------------------------------------------------
    # Tool wrappers – every docstring now follows *Google* style so that
    # `smolagents` can auto-generate JSON-schemas without errors.
    # ------------------------------------------------------------------

    @_tool
    def list_all_segment_names() -> List[str]:
        """Return the list of all segment names present in the database.

        Returns:
            A list of segment names sorted by their internal id.
        """

        return t.list_all_segment_names()

    @_tool
    def get_segment_id_by_name(partial_name: str) -> int:
        """Look up a segment’s internal id by matching part of its name.

        Args:
            partial_name: A case-insensitive substring expected to appear in the
                segment’s full name.

        Returns:
            The unique ``segment_id`` that matches *partial_name*.
        """

        return t.get_segment_id_by_name(partial_name)

    @_tool
    def get_segment_net_sales(segment_id: int, year: int) -> float:
        """Retrieve net sales for a segment in a specific year.

        Args:
            segment_id: Numeric id of the business segment.
            year: Fiscal year of interest (e.g. ``2009``).

        Returns:
            Net sales measured in *millions* of USD.
        """

        return t.get_segment_net_sales(segment_id, year)

    @_tool
    def get_segment_share_fraction(segment_id: int, year: int) -> float:
        """Return the share of consolidated sales attributable to a segment.

        Args:
            segment_id: Numeric id of the business segment.
            year: Fiscal year.

        Returns:
            The share expressed as a decimal fraction (e.g. ``0.32`` for 32%).
        """

        return t.get_segment_share_fraction(segment_id, year)

    @_tool
    def multiply_numbers(a: float, b: float) -> float:
        """Return the product of *a* and *b*.

        Args:
            a: First factor.
            b: Second factor.

        Returns:
            The product ``a * b``.
        """

        return t.multiply_numbers(a, b)

    @_tool
    def percentage_change(old_value: float, new_value: float) -> float:
        """Compute percentage change from *old_value* to *new_value*.

        Args:
            old_value: Baseline value.
            new_value: New value.

        Returns:
            Percentage change (positive → growth, negative → decline).
        """

        return t.percentage_change(old_value, new_value)

    @_tool
    def add_numbers(a: float, b: float) -> float:
        """Add two numbers.

        Args:
            a: First addend.
            b: Second addend.

        Returns:
            Sum of the two inputs.
        """

        return t.add_numbers(a, b)

    @_tool
    def get_consolidated_net_sales(year: int) -> float:
        """Directly retrieve consolidated net sales for a year.

        Args:
            year: Fiscal year (e.g. ``2009``).

        Returns:
            Consolidated net sales in millions of USD.
        """

        return t.get_consolidated_net_sales(year)

    @_tool
    def get_quarterly_consolidated_net_sales(year: int, quarter: str) -> float:
        """Retrieve consolidated sales for a specific quarter.

        Args:
            year: Fiscal year.
            quarter: One of ``'Q1'``, ``'Q2'``, ``'Q3'`` or ``'Q4'``.

        Returns:
            Net sales for the specified quarter in millions of USD.
        """

        return t.get_quarterly_consolidated_net_sales(year, quarter)

    # Register wrapped tools
    tool_list = [
        list_all_segment_names,
        get_segment_id_by_name,
        get_segment_net_sales,
        get_segment_share_fraction,
        multiply_numbers,
        percentage_change,
        add_numbers,
        get_consolidated_net_sales,
        get_quarterly_consolidated_net_sales,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )

    result = agent.run(system_prompt)
    return result.output.strip()


# ---------------------------------------------------------------------------
# CLI entry-point used by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide execution path
    if args.model_name.lower() == "mock":
        answer = _compute_answer_with_internal_logic()
        verbose_payload = {
            "mode": "mock",
            "answer": answer,
            "steps": "deterministic local computation (no LLM calls)",
        }
    else:
        answer = _build_and_run_agent(
            system_prompt,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "note": "Full reasoning & tool calls are handled by smolagents.",
        }

    # Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
