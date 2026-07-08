import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Union

# ---------------------------------------------------------------------------
# External dependency:  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool  # decorator for wrapping
except ImportError as exc:  # pragma: no cover – provided by evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies_by_keyword,
    get_company_id,
    list_share_classes_for_company,
    get_share_class_id,
    get_authorised_shares,
    get_par_value,
    compute_total_par_value,
    # Noise / distraction tool
    get_latest_market_price,
)

###############################################################################
#                       🔧  Low-level wrappers for smolagents                #
###############################################################################
# Each wrapper MUST have an explicit *return type annotation* so that the
# smolagents library can build an appropriate JSON-schema for tool calls.
###############################################################################


@_make_tool
def search_companies_by_keyword_tool(keyword: str) -> List[str]:  # type: ignore[list-item]
    """Return every company name that contains *keyword* (case-insensitive).

    Args:
        keyword: A fragment of the company name, e.g. "Skyworks".

    Returns:
        A list of matching company names.  The list can be empty when no match
        is found.
    """
    return search_companies_by_keyword(keyword)


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate *company_name* to the internal numeric company identifier.

    Args:
        company_name: Exact legal name of the company as returned by
            ``search_companies_by_keyword_tool``.

    Returns:
        The integer *company_id* used as primary key inside the database.
    """
    return get_company_id(company_name)


@_make_tool
def list_share_classes_for_company_tool(company_id: int) -> List[Dict[str, Any]]:  # type: ignore[list-item]
    """List every share class belonging to *company_id*.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        A list of dictionaries.  Each dictionary contains the keys
        ``share_class_id``, ``class_symbol`` and ``share_type``.
    """
    return list_share_classes_for_company(company_id)


@_make_tool
def get_share_class_id_tool(company_id: int, share_type: str) -> int:
    """Return the share-class ID for *share_type* of *company_id*.

    Args:
        company_id: Numeric identifier of the company.
        share_type: Share type string, e.g. "common" or "preferred".

    Returns:
        The corresponding ``share_class_id``.
    """
    return get_share_class_id(company_id, share_type)


@_make_tool
def get_authorised_shares_tool(share_class_id: int) -> int:
    """Fetch the authorised share count for *share_class_id*.

    Args:
        share_class_id: Identifier of the share class.

    Returns:
        Number of authorised shares as an integer.
    """
    return get_authorised_shares(share_class_id)


@_make_tool
def get_par_value_tool(share_class_id: int) -> Optional[float]:
    """Retrieve the per-share par value for *share_class_id*.

    Args:
        share_class_id: Identifier of the share class.

    Returns:
        Par value (float, USD) or ``None`` when the stock is no-par.
    """
    return get_par_value(share_class_id)


@_make_tool
def compute_total_par_value_tool(share_count: int, par_value: float) -> int:
    """Compute the aggregate par value in dollars.

    Args:
        share_count: Number of shares.
        par_value:   Par value per share in USD.

    Returns:
        ``share_count × par_value`` rounded to the nearest whole dollar.
    """
    return compute_total_par_value(share_count, par_value)


###############################################################################
# Distraction tool – not required for the optimal reasoning chain            #
###############################################################################


@_make_tool
def get_latest_market_price_tool(company_name: str) -> float:
    """Return the most recent (synthetic) market price for *company_name*.

    Args:
        company_name: Exact company name.

    Returns:
        Latest closing price in USD. *Irrelevant to the target question but
        available as a decoy.*
    """
    return get_latest_market_price(company_name)


###############################################################################
#                       🧠  Agent construction                               #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to every public tool wrapper.

    Args:
        model_name: Name / ID of the chat model (e.g. ``gpt-3.5-turbo``).
        api_key:    Provider API key (can also be set via the ``OPENAI_API_KEY`` env-var).
        api_base:   Optional custom API base URL.

    Returns:
        An initialised ``ToolCallingAgent`` ready to ``run(prompt)``.
    """
    tool_objects = [
        search_companies_by_keyword_tool,
        get_company_id_tool,
        list_share_classes_for_company_tool,
        get_share_class_id_tool,
        get_authorised_shares_tool,
        get_par_value_tool,
        compute_total_par_value_tool,
        # Noise tool
        get_latest_market_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # fairly verbose for debugging
        return_full_result=True,
    )


###############################################################################
#                                CLI entry-point                            #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood acceptable here
    """Run the agent on the provided system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool calls.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="Path where the agent's FINAL answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing reasoning & tool calls.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="Model provider API key.")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Optional custom API base URL.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build and run the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist results (plain + verbose JSON)
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
