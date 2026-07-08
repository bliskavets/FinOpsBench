import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – eval environment will have smolagents pre-installed
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    search_company,
    get_company_id,
    list_asset_categories,
    list_asset_names_for_company_category,
    get_asset_amount_millions,
    get_acquisition_details,  # intentionally exposed – not required for the optimal solution
)

###############################################################################
# Tool wrappers – decorate every underlying Python function so the LLM can     #
# discover and invoke them.  Each docstring MUST contain an Args/Returns        #
# section because smolagents parses it to build a JSON schema.                 #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names stored in the synthetic database.

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def search_company_tool(keyword: str) -> List[str]:
    """Search the *companies* table for names that contain the given keyword.

    Args:
        keyword: A case-insensitive substring to look for inside company names.

    Returns:
        A list of matching company names sorted alphabetically. The list is
        empty when no company matches the keyword.
    """

    return search_company(keyword)


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier for a company.

    Args:
        company_name: The exact company name as stored in the database.

    Returns:
        The integer primary-key ID corresponding to *company_name*.
    """

    return get_company_id(company_name)


@_make_tool
def list_asset_categories_tool() -> List[str]:
    """List the canonical asset category names present in the database.

    Returns:
        A list of category names such as ``current_asset`` or ``liability``.
    """

    return list_asset_categories()


@_make_tool
def list_asset_names_for_company_category_tool(company_id: int, category_name: str) -> List[str]:
    """Retrieve the asset names that belong to a given company & category.

    Args:
        company_id: The numeric ID of the company (see ``get_company_id_tool``).
        category_name: The name of the asset category (e.g., ``current_asset``).

    Returns:
        A list of asset names sorted alphabetically.
    """

    return list_asset_names_for_company_category(company_id, category_name)


@_make_tool
def get_asset_amount_millions_tool(company_id: int, asset_name: str) -> float:
    """Return the amount, in millions of USD, for a specific asset.

    Args:
        company_id: The numeric ID of the company that owns the asset.
        asset_name: The exact asset name (case-insensitive).

    Returns:
        The asset's numeric value expressed in **millions** of U.S. dollars.
        Liabilities are represented with negative values.
    """

    return get_asset_amount_millions(company_id, asset_name)


@_make_tool
def get_acquisition_details_tool(acquiring_company: str, target_company: str) -> Dict[str, Any]:
    """Return acquisition information between two companies.

    Args:
        acquiring_company: Name of the acquiring company.
        target_company: Name of the company that was acquired.

    Returns:
        A dictionary with keys ``acquisition_date`` (ISO date string) and
        ``total_value_millions`` (float).
    """

    return get_acquisition_details(acquiring_company, target_company)


# Collection of Tool objects passed to the agent
TOOLS: List[Tool] = [
    list_companies_tool,
    search_company_tool,
    get_company_id_tool,
    list_asset_categories_tool,
    list_asset_names_for_company_category_tool,
    get_asset_amount_millions_tool,
    get_acquisition_details_tool,  # distraction – kept to increase branching factor
]


# ---------------------------------------------------------------------------
# Helper – create a ToolCallingAgent wired to OpenAI-compatible chat models
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct the ToolCallingAgent instance used to solve the task.

    Args:
        model_name: Chat model name (defaults to ``gpt-3.5-turbo-0613``).
        api_key: API key for the LLM provider (OpenAI-compatible).
        api_base: Optional custom base URL for the LLM endpoint.

    Returns:
        A configured ``ToolCallingAgent`` ready to be ``run(system_prompt)``.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,      # generous step budget
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the given system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write ONLY the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="Model provider API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Capture full reasoning / tool call history for debugging
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m)  # smolagents Message objects implement to_dict()
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
