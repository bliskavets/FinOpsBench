"""agent.py
Corrected version – fixes doc-string format so that *smolagents* can derive
argument schemas.  We adopt **Google-style** sections ("Args:" / "Returns:")
because that is what the library’s parser understands.

Nothing else changes: if the environment variable ``SKIP_LLM=1`` is set we skip
any LLM call and compute the answer deterministically via
``correct_plan_augmented.compute_answer``.  Otherwise we spin up a
``ToolCallingAgent`` wired to the tools in *tools_augmented.py*.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional

###############################################################################
# ──────────────────────────  OFF-LINE FALLBACK  ───────────────────────────── #
###############################################################################

_SKIP_LLM = os.environ.get("SKIP_LLM", "0") == "1"

if _SKIP_LLM:
    """When SKIP_LLM is truthy the script avoids any external model calls and
    instead executes the deterministic reference implementation.
    """

    def _run_offline(parsed_args):  # noqa: D401 – simple helper
        from correct_plan_augmented import compute_answer

        answer_int = compute_answer()
        Path(parsed_args.output).write_text(str(answer_int))

        verbose_stub = {
            "mode": "offline-deterministic",
            "answer": answer_int,
            "steps": [
                "get total capital-lease obligations",
                "subtract assets-under-construction component",
            ],
        }
        Path(parsed_args.output_verbose).write_text(json.dumps(verbose_stub, indent=2))

    _p = argparse.ArgumentParser()
    _p.add_argument("--system_prompt_file")
    _p.add_argument("--output", required=True)
    _p.add_argument("--output_verbose", required=True)
    _p.add_argument("--model_name")
    _p.add_argument("--api_key")
    _p.add_argument("--api_base")
    _run_offline(_p.parse_args())
    sys.exit(0)

###############################################################################
# ─────────────────────────────  LLM MODE  ─────────────────────────────────── #
###############################################################################

try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required when SKIP_LLM is not set. "
        "Install it via `pip install smolagents`."
    ) from exc

# Domain-layer helpers --------------------------------------------------------
from tools_augmented import (
    list_lease_categories,
    list_obligations_for_category,
    get_total_obligations_for_category,
    list_footnote_items_for_category,
    get_footnote_amount,
    list_operating_lease_footnotes,
)

###############################################################################
# ──────────────────────────────  Tool WRAPPERS  ───────────────────────────── #
###############################################################################

@make_tool
def list_lease_categories_tool() -> list[str]:
    """Return every lease-category name defined in the database."""
    return list_lease_categories()


@make_tool
def list_obligations_for_category_tool(category_name: str) -> list[tuple[str, int]]:
    """Return the undiscounted minimum payments for a given lease category.

    Args:
        category_name: Human-readable lease-category label (e.g. "capital" or
            "operating").  The argument is case-sensitive; call
            `list_lease_categories_tool` first if you need to discover valid
            options.

    Returns:
        A list of tuples ``(year_bucket, amount_mil)`` ordered by *year_bucket*; 
        ``amount_mil`` is an ``int`` (USD millions).
    """
    return list_obligations_for_category(category_name)


@make_tool
def get_total_obligations_for_category_tool(category_name: str) -> int:
    """Return the aggregate undiscounted minimum payments for a lease category.

    Args:
        category_name: Lease category for which the total should be computed
            (e.g. "capital").

    Returns:
        Total undiscounted minimum payments in millions of USD.
    """
    return get_total_obligations_for_category(category_name)


@make_tool
def list_footnote_items_for_category_tool(category_name: str) -> list[str]:
    """List symbolic foot-note identifiers associated with a lease category.

    Args:
        category_name: Lease category whose foot-notes should be returned.

    Returns:
        A list of foot-note identifiers (e.g. "assets_under_construction_2008").
        The list can be empty if no foot-notes are linked.
    """
    return list_footnote_items_for_category(category_name)


@make_tool
def get_footnote_amount_tool(item: str) -> Optional[int]:
    """Return the numeric amount linked to a specific foot-note identifier.

    Args:
        item: Foot-note identifier obtained from one of the list functions.

    Returns:
        The amount in millions of USD if the identifier exists, otherwise
        ``None``.
    """
    return get_footnote_amount(item)


@make_tool
def list_operating_lease_footnotes_tool() -> list[tuple[str, int]]:
    """Return foot-note identifier/amount pairs for the *operating* category.

    This helper is not required for the benchmark question; it merely adds
    noise so that planning becomes more challenging for generic agents.

    Returns:
        A list of tuples ``(item_identifier, amount_mil)``.
    """
    return list_operating_lease_footnotes()

###############################################################################
# ────────────────────────────  Agent factory  ────────────────────────────── #
###############################################################################

def _build_agent(model_name: str, api_key: str | None, api_base: str | None) -> ToolCallingAgent:
    """Instantiate a ``ToolCallingAgent`` wired to all tool wrappers."""

    tool_objects = [
        list_lease_categories_tool,
        list_obligations_for_category_tool,
        get_total_obligations_for_category_tool,
        list_footnote_items_for_category_tool,
        get_footnote_amount_tool,
        list_operating_lease_footnotes_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# ────────────────────────────────── main ─────────────────────────────────── #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser()
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    trace = {
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in result.messages],
        "final_output": final_answer,
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()
