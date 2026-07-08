import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the package is expected in the eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives implemented in *tools_augmented.py*              
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_year_labels,
    get_year_id,
    list_benefit_categories,
    get_category_id,
    list_categories_for_year,
    get_payment_amount_by_ids,
    list_espp_years,
    get_espp_sales,
)

###############################################################################
# smolagents.Tool wrappers with **well-formed docstrings**                     
###############################################################################

@_make_tool
def list_year_labels_tool() -> List[str]:
    """Return every year label stored in the benefit tables.

    Returns:
        A list of year-label strings such as ["2005", "2006", "2007", ...].
    """
    return list_year_labels()


@_make_tool
def get_year_id_tool(year_label: str) -> int:
    """Translate a human-readable *year_label* into its internal ID.

    Args:
        year_label: Fiscal-year label used in the financial statements
            (e.g., "2007" or "2010-2014").

    Returns:
        Integer surrogate primary-key ID corresponding to *year_label*.
    """
    return get_year_id(year_label)


@_make_tool
def list_benefit_categories_tool() -> List[str]:
    """Return all benefit-category names found in the database.

    Returns:
        A list of strings such as ["pension", "other_postretirement", ...].
    """
    return list_benefit_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a benefit *category_name* into its internal ID.

    Args:
        category_name: Name of the benefit category (e.g., "pension").

    Returns:
        Integer surrogate primary-key ID for the supplied category.
    """
    return get_category_id(category_name)


@_make_tool
def list_categories_for_year_tool(year_label: str) -> List[str]:
    """Return benefit-category names that have payments for *year_label*.

    Args:
        year_label: Fiscal-year label of interest.

    Returns:
        A list of category names that have non-zero payment records for that
        year.
    """
    return list_categories_for_year(year_label)


@_make_tool
def get_payment_amount_by_ids_tool(year_id: int, category_id: int) -> int:
    """Return the payment amount for a (year_id, category_id) tuple.

    Args:
        year_id: Surrogate ID obtained from get_year_id_tool.
        category_id: Surrogate ID obtained from get_category_id_tool.

    Returns:
        Integer amount (USD millions) for the specified combination.  Returns
        0 if no record exists.
    """
    return get_payment_amount_by_ids(year_id, category_id)

###############################################################################
# Distractor ESPP-related wrappers                                            
###############################################################################

@_make_tool
def list_espp_years_tool() -> List[int]:
    """Return calendar years for which ESPP-sales data is available.

    Returns:
        A list of integer years (e.g., [2000, 2001, ...]).
    """
    return list_espp_years()


@_make_tool
def get_espp_sales_tool(year: int) -> Dict[str, Any]:
    """Return ESPP sales statistics for *year* (distractor tool).

    Args:
        year: Calendar year.

    Returns:
        A dictionary with keys ``shares_sold`` (int) and ``avg_discount_price``
        (float).  Returns an empty dict if the year is not present.
    """
    return get_espp_sales(year)

###############################################################################
# Helper to build the ToolCallingAgent                                        
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model to use (OpenAI-style).
        api_key: Optional API key for the model provider.
        api_base: Optional alternative API base URL.

    Returns:
        An initialised ToolCallingAgent ready to process a system prompt.
    """

    tool_objects: List[Tool] = [
        list_year_labels_tool,
        get_year_id_tool,
        list_benefit_categories_tool,
        get_category_id_tool,
        list_categories_for_year_tool,
        get_payment_amount_by_ids_tool,
        list_espp_years_tool,      # decoy
        get_espp_sales_tool,       # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,          # generous allowance
        verbosity_level=20,    # capture full reasoning for debugging
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                             
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent with tool usage.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to write a JSON dump of the agent's full reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Name of the chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the API (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build & run the agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # The StructuredChatResult exposes .output (final answer) and .messages
    final_answer: str = str(result.output).strip()

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
