import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # decorator → Tool object
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – the evaluation image *must* provide it
    raise ImportError(
        "The 'smolagents' package is required but missing. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_fiscal_years,
    list_timeframes,
    list_available_categories,
    get_amount,
    get_average_amount_across_years,  # decoy – intentionally exposed
)

###############################################################################
# 1️⃣  Wrap every helper in a `Tool` so the LLM can invoke it via function-calls
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company name contained in the synthetic database."""

    return list_companies()


@_make_tool
def list_fiscal_years_tool(company: str) -> List[int]:
    """Return the fiscal years that have data for a company.

    Args:
        company: Company name (case-insensitive).

    Returns:
        A sorted list of fiscal years for which contractual-obligation data
        exist for *company*.  Empty list if the company is unknown.
    """

    return list_fiscal_years(company)


@_make_tool
def list_timeframes_tool() -> List[str]:
    """Return the canonical timeframe codes that can be queried."""

    return list_timeframes()


@_make_tool
def list_available_categories_tool(company: str, fiscal_year: int) -> List[str]:
    """Return obligation categories for a (company, fiscal_year) pair.

    Args:
        company: Company name (case-insensitive).
        fiscal_year: Fiscal year of interest (e.g. 2002).

    Returns:
        A sorted list of obligation categories recorded for the specified
        company and fiscal year.
    """

    return list_available_categories(company, fiscal_year)


@_make_tool
def get_amount_tool(
    company: str,
    fiscal_year: int,
    category: str,
    timeframe: str,
) -> Optional[float]:
    """Return the numeric amount stored for the given combination.

    Args:
        company: Company name.
        fiscal_year: Four-digit fiscal year.
        category: Obligation category (exact text).
        timeframe: Timeframe code such as ``"total"`` or ``"less_than_1_year"``.

    Returns:
        The monetary amount as ``float`` or ``None`` when the combination is
        absent in the database.
    """

    return get_amount(company, fiscal_year, category, timeframe)


# ---------------------------------------------------------------------------
# Decoy helper – increases search space for the agent
# ---------------------------------------------------------------------------

@_make_tool
def get_average_amount_across_years_tool(
    company: str,
    category: str,
    timeframe: str,
) -> Optional[float]:
    """Return the *average* amount across all fiscal years (decoy).

    Args:
        company: Company name.
        category: Obligation category.
        timeframe: Timeframe code.

    Returns:
        Average amount across every fiscal year or ``None`` if data are missing.
    """

    return get_average_amount_across_years(company, category, timeframe)


###############################################################################
# 2️⃣  Build a ready-to-run `ToolCallingAgent` wired to the above tools
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key.  If ``None``, defaults to ``OPENAI_API_KEY`` env var.
        api_base: Optional custom API base URL for compatible endpoints.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """

    tool_objs = [
        list_companies_tool,
        list_fiscal_years_tool,
        list_timeframes_tool,
        list_available_categories_tool,
        get_amount_tool,
        get_average_amount_across_years_tool,  # decoy – exposed intentionally
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,        # optimal path needs ~5, give some head-room
        verbosity_level=20,  # detailed trace for evaluation
        return_full_result=True,
    )
    return agent


###############################################################################
# 3️⃣  CLI entry-point – executed by the evaluation harness
###############################################################################

def main() -> None:
    """Run the LLM agent on a given system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (overrides env var)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text("utf-8")

    # 2️⃣  Build & execute the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key or os.getenv("OPENAI_API_KEY"),
        api_base=args.api_base,
    )

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Serialise messages for debugging
    messages_serialisable: List[Dict[str, Any]] = []
    for m in result.messages:
        entry: Dict[str, Any] = {
            "role": getattr(m, "role", "unknown"),
            "content": getattr(m, "content", str(m)),
        }
        if hasattr(m, "name"):
            entry["name"] = m.name  # type: ignore[attr-defined]
        messages_serialisable.append(entry)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": messages_serialisable,
    }

    # 4️⃣  Persist outputs expected by the evaluation harness
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()