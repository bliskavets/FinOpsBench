import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in eval environment
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_partners,
    get_partner_id,
    get_partner_revenue_by_category_and_year,
    get_company_total_revenue,
    get_total_revenue_by_category,
    get_quarterly_revenue,
)

###############################################################################
# smolagents-compatible wrappers                                              #
###############################################################################

@make_tool
def list_all_partners_tool() -> List[str]:
    """Return an alphabetised list of every collaboration partner stored in the system."""
    return list_all_partners()


@make_tool
def get_partner_id_tool(partner_name: str) -> Optional[int]:
    """Resolve a partner's *name* to its internal identifier.

    Args:
        partner_name: Human-readable partner name (case-insensitive).

    Returns:
        Integer id if the partner exists otherwise **None**.
    """
    return get_partner_id(partner_name)


@make_tool
def get_partner_revenue_by_category_and_year_tool(
    partner_id: int,
    category_name: str,
    fiscal_year: int,
) -> Optional[float]:
    """Aggregate revenue (in millions USD) for a partner / category / year.

    Args:
        partner_id: Numeric identifier obtained via ``get_partner_id_tool``.
        category_name: Revenue category to aggregate (e.g. "collaboration").
        fiscal_year: Four-digit fiscal year (e.g. 2009).

    Returns:
        Revenue amount (millions USD) or **None** if no matching rows.
    """
    return get_partner_revenue_by_category_and_year(partner_id, category_name, fiscal_year)


@make_tool
def get_company_total_revenue_tool(year: int) -> Optional[float]:
    """Return the company's *total* revenue for a given fiscal year (millions USD).

    Args:
        year: Fiscal year (e.g. 2009).

    Returns:
        Total revenue in millions USD or **None** if unavailable.
    """
    return get_company_total_revenue(year)

# ---------------------------------------------------------------------------
# Extra / decoy tools – not strictly needed for the optimal reasoning path
# ---------------------------------------------------------------------------

@make_tool
def get_total_revenue_by_category_tool(year: int, category_name: str) -> Optional[float]:
    """Company-wide revenue for the specified category and year (millions USD).

    Args:
        year: Fiscal year.
        category_name: Category name (e.g. "collaboration").

    Returns:
        Aggregated revenue for the category or **None**.
    """
    return get_total_revenue_by_category(year, category_name)


@make_tool
def get_quarterly_revenue_tool(year: int, quarter: int) -> float:
    """Total revenue (all categories) for a single fiscal quarter.

    Args:
        year: Fiscal year.
        quarter: Fiscal quarter (1-4).

    Returns:
        Revenue amount in millions USD (0.0 if no data).
    """
    return get_quarterly_revenue(year, quarter)

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a *smolagents* ``ToolCallingAgent`` bound to our tools."""

    tool_objects = [
        list_all_partners_tool,
        get_partner_id_tool,
        get_partner_revenue_by_category_and_year_tool,
        get_company_total_revenue_tool,
        get_total_revenue_by_category_tool,  # decoy
        get_quarterly_revenue_tool,          # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=2,
        return_full_result=True,
    )
    return agent

###############################################################################
# Serialisation helper                                                        #
###############################################################################

def _serialise_messages(messages: Any) -> Any:
    """Convert *messages* returned by smolagents into JSON-serialisable structures."""
    if messages is None:
        return []

    serialised: List[Any] = []
    for m in messages:
        if hasattr(m, "to_dict"):
            try:
                serialised.append(m.to_dict())
                continue
            except Exception:  # pragma: no cover – defensive
                pass
        serialised.append(str(m))
    return serialised

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the API")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # smolagents may return either a dict or an object with attributes.
    if isinstance(result, dict):
        final_answer: str = str(result.get("output", "")).strip()
        messages = result.get("messages")
    else:
        final_answer = str(getattr(result, "output", "")).strip()
        messages = getattr(result, "messages", None)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise_messages(messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
