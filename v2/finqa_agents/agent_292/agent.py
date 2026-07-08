import argparse
import json
import os
from pathlib import Path
from typing import Optional, List, Tuple

from smolagents.models import OpenAIModel

try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' python package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
#  Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_commitment_years,
    fetch_commitment_breakdown,
    fetch_commitment_summary,
    list_operating_expense_years,
    fetch_operating_expense,
)

# ---------------------------------------------------------------------------
#  Tool wrappers – **all** docstrings follow the pattern expected by
#  ``smolagents.tools.tool`` so that JSON-schema generation succeeds.
# ---------------------------------------------------------------------------


@_make_tool
def list_commitment_years_tool() -> List[str]:
    """Return all fiscal years for which commitment *component* data exists.

    Returns:
        A list of year strings such as `["2016", "2017", ...]`.
    """
    return list_commitment_years()


@_make_tool
def fetch_commitment_breakdown_tool(year: str) -> List[Tuple[str, float]]:
    """Retrieve the purchase-commitment **components** for a given year.

    Args:
        year: Fiscal year of interest (for example "2016").

    Returns:
        A list of tuples where each tuple is `(component_name, amount_in_millions)`.
        Example: `[('fiber', 47.65), ('energy', 28.59), ('other', 19.06)]`.
    """
    return fetch_commitment_breakdown(year)


@_make_tool
def fetch_commitment_summary_tool(category: str) -> float:
    """Return an already-calculated *summary* amount for a category.

    Args:
        category: One of the high-level summary buckets disclosed by the
            company – e.g. ``"total"`` or ``"thereafter"``.

    Returns:
        Amount (in millions of USD) associated with the requested *category*.
    """
    return fetch_commitment_summary(category)


# ─────────────────────────────────────────────────────────────────────────────
#  Decoy / supplementary tools – not required for the optimal answer but made
#  available to the agent.  They follow the same strict docstring formatting.
# ─────────────────────────────────────────────────────────────────────────────


@_make_tool
def list_operating_expense_years_tool() -> List[int]:
    """Return years for which operating-expense data is available (decoy).

    Returns:
        A list of fiscal years such as `[2014, 2015, 2016, 2017]`.
    """
    return list_operating_expense_years()


@_make_tool
def fetch_operating_expense_tool(year: int) -> float:
    """Return the operating-expense figure for *year* (decoy).

    Args:
        year: Fiscal year as an integer, e.g. ``2016``.

    Returns:
        Amount of operating expense for the specified year (millions of USD).
    """
    return fetch_operating_expense(year)


# ---------------------------------------------------------------------------
#  Utility: build the ToolCallingAgent wired to our defined tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent.

    The agent is equipped with both the essential tools for answering the
    purchase-commitment question and several distractor tools.

    Args:
        model_name: Underlying chat-model ID (defaults to OpenAI's GPT-3.5).
        api_key:   OpenAI API key (falls back to the OPENAI_API_KEY env var).
        api_base:  Optional custom base URL for OpenAI-compatible endpoints.

    Returns:
        An initialised ``ToolCallingAgent`` ready to be run with a prompt.
    """

    tool_objs = [
        list_commitment_years_tool,
        fetch_commitment_breakdown_tool,
        fetch_commitment_summary_tool,
        list_operating_expense_years_tool,  # decoy
        fetch_operating_expense_tool,       # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
#  Main CLI entry-point – mirrors the structure used in evaluation harnesses
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on a system prompt and persist both answer and trace."""

    parser = argparse.ArgumentParser(description="Run the purchase-commitment QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing messages & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for OpenAIModel")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key (env var fallback)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent ---------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
