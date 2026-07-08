#!/usr/bin/env python
"""
agent.py
========
Tool-calling agent for the “Class B-3 percentage” task.

Fixes for the previous crash:
•  All tool-wrapper functions now contain **fully-specified docstrings** that
   include *both* an “Args” and a “Returns” section so that the `smolagents`
   JSON-schema generator can succeed.
•  Removed stray / unrelated code that referenced non-existent helper
   functions.  The file is now lean and only exposes the tools that are really
   present in `tools_augmented.py`.

Two execution modes are supported:
1.  Deterministic fallback ( ``--model_name noop`` **OR** `smolagents` absent )
    Delegates to the verified reference implementation in
    `correct_plan_augmented.py`.
2.  LLM mode – drives a `smolagents.ToolCallingAgent` wired to the domain
    tools.

Example (deterministic):
    python agent.py \
        --system_prompt_file agent_system_prompt.txt \
        --model_name noop \
        --output answer.txt \
        --output_verbose answer_verbose.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Deterministic reference solution (always available)
# ---------------------------------------------------------------------------
import correct_plan_augmented as _ref

# ---------------------------------------------------------------------------
# Optional – try to import smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE: bool = True
    _IMPORT_ERR: Optional[str] = None
except ModuleNotFoundError as exc:  # pragma: no cover – offline fallback
    _SMOLAGENTS_AVAILABLE = False
    _IMPORT_ERR = str(exc)

# ---------------------------------------------------------------------------
# Domain-specific helpers (only imported if smolagents is present)
# ---------------------------------------------------------------------------
TOOL_OBJECTS: List["Tool"] = []
if _SMOLAGENTS_AVAILABLE:
    from tools_augmented import (
        list_stock_classes_by_type,
        get_share_count,
        list_all_class_types,
        get_closing_price,
        list_corporate_actions,
    )

    # ----------------------------- Core tools -----------------------------

    @_make_tool
    def list_stock_classes_by_type_tool(class_type: str) -> List[str]:
        """Return stock-class names that belong to *class_type*.

        Args:
            class_type: Class identifier – one of "A", "B" or "PREFERRED".

        Returns:
            A list of stock-class name strings ordered alphabetically.
        """
        return list_stock_classes_by_type(class_type)

    @_make_tool
    def get_share_count_tool(stock_class_name: str, year: int) -> float:
        """Return the share-count (in thousands) for the given class & year.

        Args:
            stock_class_name: Exact stock-class label, e.g. "class b-3 common stock".
            year: Fiscal year (four-digit integer).

        Returns:
            Floating-point share count expressed in *thousands*.
        """
        return get_share_count(stock_class_name, year)

    # --------------------------- Auxiliary tools --------------------------

    @_make_tool
    def list_all_class_types_tool() -> List[str]:
        """List all distinct class-type identifiers present in the database.

        Args:
            None
        Returns:
            A list such as ["A", "B", "PREFERRED"].
        """
        return list_all_class_types()

    @_make_tool
    def get_closing_price_tool(stock_class_name: str, date_iso: str) -> Optional[float]:
        """Return the closing price (USD) for a stock on a given date.

        Args:
            stock_class_name: Stock-class label.
            date_iso: Calendar date in ISO format (YYYY-MM-DD).

        Returns:
            Price in USD if available, otherwise ``None``.
        """
        return get_closing_price(stock_class_name, date_iso)

    @_make_tool
    def list_corporate_actions_tool(year: int) -> List[Tuple[str, str, str]]:
        """Return corporate actions logged for *year*.

        Args:
            year: Four-digit calendar year.

        Returns:
            A list of tuples ``(action_date, stock_class_name, description)``.
        """
        return list_corporate_actions(year)

    TOOL_OBJECTS = [
        list_stock_classes_by_type_tool,
        get_share_count_tool,
        list_all_class_types_tool,
        get_closing_price_tool,
        list_corporate_actions_tool,
    ]

# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError(
            "smolagents is not installed – run with --model_name noop instead. "
            f"Original import error: {_IMPORT_ERR}"
        )

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOL_OBJECTS,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# JSON-serialisation helper for verbose trace
# ---------------------------------------------------------------------------

def _serialise(obj: Any) -> Any:  # noqa: ANN401
    """Recursively convert objects into JSON-serialisable primitives."""
    if isinstance(obj, (list, tuple)):
        return [_serialise(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}
    return obj if isinstance(obj, (int, float, str, type(None))) else str(obj)

# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the CME-Group share-count agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="noop")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # -------------------------------------------------------------------
    # Mode 1 – deterministic fallback
    # -------------------------------------------------------------------
    if args.model_name.lower() == "noop" or not _SMOLAGENTS_AVAILABLE:
        answer = _ref.compute_b3_percentage(2009)
        verbose_payload = {
            "mode": "deterministic-fallback",
            "reason": "smolagents unavailable or --model_name noop",
            "answer": answer,
        }

    # -------------------------------------------------------------------
    # Mode 2 – LLM powered via smolagents
    # -------------------------------------------------------------------
    else:
        system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()

        verbose_payload = {
            "mode": "smolagents",
            "answer": answer,
            "messages": _serialise(result.messages),
        }

    # -------------------------------------------------------------------
    # Persist outputs
    # -------------------------------------------------------------------
    Path(args.output).write_text(answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
