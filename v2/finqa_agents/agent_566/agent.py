import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra installs it
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tooling (augmented dataset accessors)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_payment_categories,
    get_category_code,
    list_operating_companies,
    get_company_payments,
    get_company_region,
    list_fuel_contracts,
    get_latest_payment,
)

###############################################################################
# smolagents-compatible wrappers with COMPLETE docstrings
###############################################################################

@make_tool
def list_payment_categories_tool() -> List[Tuple[str, str]]:
    """Return all payment category codes with their human-readable descriptions."""

    return list_payment_categories()


@make_tool
def get_category_code_tool(description_substring: str) -> Optional[str]:
    """Find a *category_code* by fuzzy-matching its description.

    Args:
        description_substring: A case-insensitive substring that should appear
            within the category description (e.g. "intra-system").

    Returns:
        The unique matching category_code, or ``None`` if no match exists.
    """

    return get_category_code(description_substring)


@make_tool
def list_operating_companies_tool() -> List[str]:
    """List every operating company name present in the database (sorted)."""

    return list_operating_companies()


@make_tool
def get_company_payments_tool(
    company_name: str,
    category_code: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[Tuple[str, float]]:
    """Retrieve payments for *company_name* within one *category_code*.

    Args:
        company_name: Exact company display name (case-insensitive match).
        category_code: The payment category code to filter on (e.g. "INTRA_SYS").
        start_date: Optional inclusive lower bound in ``YYYY-MM-DD`` format.
        end_date:   Optional inclusive upper bound in ``YYYY-MM-DD`` format.

    Returns:
        A list of ``(effective_date, amount_million)`` tuples ordered by date.
    """

    return get_company_payments(company_name, category_code, start_date, end_date)


@make_tool
def get_company_region_tool(company_name: str) -> Optional[str]:
    """Return the two-letter region code (state) for *company_name*.

    Args:
        company_name: Full display name of the utility operating company.

    Returns:
        Two-letter region code (e.g. "TX") or ``None`` if the company is not found.
    """

    return get_company_region(company_name)


@make_tool
def list_fuel_contracts_tool(company_name: str) -> List[Dict[str, Any]]:
    """Return fuel-contract details for *company_name* (a deliberate distraction).

    Args:
        company_name: Company for which to retrieve contract information.

    Returns:
        A list of dictionaries – each describing a fuel contract – ordered by start date.
    """

    return list_fuel_contracts(company_name)


@make_tool
def get_latest_payment_tool(company_name: str, category_code: str) -> Optional[Tuple[str, float]]:
    """Return the most recent payment entry for the company/category combination.

    Args:
        company_name: Operating company name.
        category_code: Payment category code.

    Returns:
        ``(effective_date, amount_million)`` for the latest record, or ``None`` if absent.
    """

    return get_latest_payment(company_name, category_code)


# Bundle tools so we can register them with the agent
TOOLS = [
    list_payment_categories_tool,
    get_category_code_tool,
    list_operating_companies_tool,
    get_company_payments_tool,
    get_company_region_tool,
    list_fuel_contracts_tool,
    get_latest_payment_tool,
]


# ---------------------------------------------------------------------------
# Helper – build ToolCallingAgent wired to the above tool wrappers
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* instance.

    Args:
        model_name: Chat-model identifier understood by smolagents (e.g. ``gpt-3.5-turbo-0613``).
        api_key:    Provider API key (or ``None`` if handled via environment variables).
        api_base:   Optional alternative base URL for OpenAI-compatible APIs.

    Returns:
        Configured ``ToolCallingAgent`` ready to execute.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,         # plenty for multi-hop reasoning
        verbosity_level=0,    # keep stdout clean; full trace saved to JSON
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# JSON-serialisation helper for verbose output
# ---------------------------------------------------------------------------

def _serialise_run_result(run_result: Any) -> Dict[str, Any]:
    """Convert smolagents *run_result* into a JSON-serialisable dict."""

    def _safe(obj: Any) -> Any:
        try:
            json.dumps(obj)
            return obj
        except TypeError:
            return str(obj)

    payload: Dict[str, Any] = {"output": getattr(run_result, "output", None)}

    for attr in ("messages", "calls", "tool_calls", "steps", "trace"):
        if hasattr(run_result, attr):
            payload[attr] = _safe(getattr(run_result, attr))

    payload.setdefault("raw", repr(run_result))
    return payload


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – keep signature stable
    """Run the agent on the supplied system prompt and save results."""

    parser = argparse.ArgumentParser(description="Execute the Entergy payments QA agent (smolagents).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool usage")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="Provider API key (optional)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = str(getattr(run_result, "output", "")).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = _serialise_run_result(run_result)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()