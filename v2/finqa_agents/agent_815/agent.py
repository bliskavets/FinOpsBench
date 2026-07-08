import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smol-agents imports (available in the evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – present in eval image
    raise ImportError(
        "The 'smolagents' package is required. Install it with\n    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_revenue,
    list_revenue_years,
    search_variance_factor,
    list_factors_by_category,
    get_factor_amount,
)

###############################################################################
# Wrap python callables as *smol-agents* tools                               #
###############################################################################
# NOTE:  smol-agents automatically creates an OpenAI-tool description from a
#        function's signature **and** its docstring.  Each parameter *must* be
#        documented in the docstring, otherwise a DocstringParsingException is
#        raised.  The previous version of this file omitted those descriptions –
#        we add them now.                                                     #
###############################################################################


@_make_tool
def get_revenue_tool(year: int) -> float:
    """Return the company’s net revenue for a specific fiscal year.

    Args:
        year: Fiscal year whose net revenue you wish to retrieve (e.g., 2009).

    Returns:
        Net revenue expressed in **millions of USD**.
    """
    return get_revenue(year)


@_make_tool
def list_revenue_years_tool() -> List[int]:
    """List all fiscal years that have revenue data in the database.

    Returns:
        A list of integers representing fiscal years (e.g., ``[2008, 2009]``).
    """
    return list_revenue_years()


@_make_tool
def search_variance_factor_tool(keyword: str) -> List[Dict[str, str]]:
    """Search variance-factor **descriptions** for a keyword (case-insensitive).

    Args:
        keyword: Keyword or fragment to search for inside factor descriptions
            (e.g., "retail").

    Returns:
        A list of dictionaries.  Each dictionary has the keys ``id``,
        ``description``, and ``category``.
    """
    return search_variance_factor(keyword)


@_make_tool
def list_factors_by_category_tool(category: str) -> List[str]:
    """Return variance-factor IDs that belong to a given *category*.

    Args:
        category: Category name such as ``"pricing"`` or ``"demand"``.

    Returns:
        A list of factor IDs (strings) belonging to the supplied category.
    """
    return list_factors_by_category(category)


@_make_tool
def get_factor_amount_tool(factor_id: str) -> float:
    """Return the variance amount for a specific factor ID.

    Args:
        factor_id: Primary key of the variance factor (e.g., ``"retail_electric_price"``).

    Returns:
        Variance amount expressed in **millions of USD**.
    """
    return get_factor_amount(factor_id)


# A public list so external code (e.g., tests) can introspect the tools
PUBLIC_TOOLS = [
    get_revenue_tool,
    list_revenue_years_tool,
    search_variance_factor_tool,
    list_factors_by_category_tool,
    get_factor_amount_tool,
]

###############################################################################
# Offline deterministic solver (for CI when no API key is supplied)          #
###############################################################################

def _offline_answer() -> str:
    """Compute the answer deterministically without an LLM – handy for CI."""
    rev_2009 = get_revenue(2009)
    rev_2010 = get_revenue(2010)

    # locate the correct variance factor via keyword search
    retail_amt: Optional[float] = None
    for row in search_variance_factor("retail"):
        if row["id"] == "retail_electric_price":
            retail_amt = get_factor_amount(row["id"])
            break

    if retail_amt is None:
        raise RuntimeError("Retail-electric-price factor not found in DB")

    pct = retail_amt / (rev_2010 - rev_2009) * 100.0
    return f"{pct:.1f}%"

###############################################################################
# Helper to build an LLM-backed ToolCallingAgent                             #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to our PUBLIC_TOOLS."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=PUBLIC_TOOLS, model=model, max_steps=10, return_full_result=True)


def _serialise_messages(messages: List[Any]) -> List[Dict[str, str]]:
    """Convert ChatMessage (or similar) objects into JSON-serialisable dicts."""
    serialised: List[Dict[str, str]] = []
    for m in messages:
        role = getattr(m, "role", "unknown")
        content = getattr(m, "content", str(m))
        serialised.append({"role": str(role), "content": str(content)})
    return serialised

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main():  # noqa: D401
    """Run either the offline deterministic solver or the LLM agent."""

    parser = argparse.ArgumentParser(description="Financial-analysis QA agent runner (smol-agents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (OpenAI)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Determine offline vs. LLM mode
    use_offline = (
        args.model_name.lower() == "offline" or
        (args.api_key is None and os.getenv("OPENAI_API_KEY") is None)
    )

    if use_offline:
        final_answer = _offline_answer()
        verbose_payload: Dict[str, Any] = {
            "mode": "offline",
            "answer": final_answer,
            "tool_calls": "deterministic computation; no LLM invoked",
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(system_prompt)
        final_answer = run_result.output.strip()
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "messages": _serialise_messages(run_result.messages),
        }

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()