import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependencies – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running agent.py"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_asset_ids_by_name_keywords,
    filter_asset_ids_by_region,
    get_locations_for_asset,
    get_company_interest_percentage,
    list_ownership_records,
    list_company_asset_ids,
    get_asset_category,
)

###############################################################################
# Tool wrappers – each decorated function exposes a DB helper as an LLM *tool* #
###############################################################################


@_tool
def find_asset_ids_by_name_keywords_tool(keywords: List[str]) -> List[int]:
    """Locate assets whose *asset_name* contains **all** supplied keywords.

    Args:
        keywords: A list of words or phrases.  Every keyword (case-insensitive)
            must be found somewhere in the *asset_name* column for an asset to
            match.

    Returns:
        A list of integer ``asset_id`` values that satisfy the filter.  The
        list may be empty if no assets meet the criteria.
    """
    return find_asset_ids_by_name_keywords(keywords)


@_tool
def filter_asset_ids_by_region_tool(asset_ids: List[int], region_keyword: str) -> List[int]:
    """Filter a set of asset IDs to those located in a given region.

    Args:
        asset_ids: A list of candidate ``asset_id`` integers obtained from some
            prior search (e.g., by name keywords).
        region_keyword: Case-insensitive substring that must appear in the
            *region* field of the asset's location (for example, "Fort
            McMurray").

    Returns:
        A (possibly empty) list of ``asset_id`` values whose *region* contains
        the provided ``region_keyword``.
    """
    return filter_asset_ids_by_region(asset_ids, region_keyword)


@_tool
def get_locations_for_asset_tool(asset_id: int) -> List[Dict[str, Any]]:
    """Retrieve the geographic records associated with an asset.

    Args:
        asset_id: The primary-key ID of the asset of interest.

    Returns:
        A list of dictionaries, one per location row.  Each dict has the keys
        ``location_id``, ``region``, ``province_state``, and ``country``.
    """
    return get_locations_for_asset(asset_id)


@_tool
def get_company_interest_percentage_tool(asset_id: int, company_name: str) -> Optional[int]:
    """Return the ownership percentage a company holds in an asset.

    Args:
        asset_id: The ID of the asset for which ownership information is
            requested.
        company_name: The exact (case-insensitive) company name to look up – for
            example, "Our Corporation".

    Returns:
        The integer ownership percentage (e.g., ``20``).  If the company does
        not have a recorded stake in the asset, the function returns ``None``.
    """
    return get_company_interest_percentage(asset_id, company_name)


@_tool
def list_ownership_records_tool(asset_id: int) -> List[Dict[str, Any]]:
    """List *all* ownership records for a given asset.

    Args:
        asset_id: The asset whose ownership table should be returned.

    Returns:
        A list of dictionaries.  Each dict contains ``ownership_id``,
        ``company_name``, ``ownership_role``, and ``interest_pct``.
    """
    return list_ownership_records(asset_id)


@_tool
def list_company_asset_ids_tool(company_name: str) -> List[int]:
    """Return IDs of every asset in which *company_name* owns a stake.

    Args:
        company_name: The company name to search for (case-insensitive).

    Returns:
        A list of ``asset_id`` integers.  The list is empty if the company has
        no ownership interests in the database.
    """
    return list_company_asset_ids(company_name)


@_tool
def get_asset_category_tool(asset_id: int) -> str:
    """Return the category label assigned to *asset_id*.

    Args:
        asset_id: The primary-key ID of the asset.

    Returns:
        The string stored in the ``asset_category`` column – e.g., "mining",
        "upgrader", or "pipeline".
    """
    return get_asset_category(asset_id)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Identifier for the chat-completion model (e.g.,
            ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider (OpenAI-compatible).
        api_base: Optional alternate base URL for the API endpoint.

    Returns:
        A configured ``ToolCallingAgent`` instance ready to process prompts.
    """
    tool_list = [
        find_asset_ids_by_name_keywords_tool,
        filter_asset_ids_by_region_tool,
        get_locations_for_asset_tool,
        get_company_interest_percentage_tool,
        list_ownership_records_tool,
        list_company_asset_ids_tool,
        get_asset_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=12,          # allow a generous number of reasoning turns
        verbosity_level=10,    # moderate verbosity for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent on a system prompt
# ---------------------------------------------------------------------------

def main() -> None:
    """Launch the agent, save the final answer and a verbose trace to disk."""

    parser = argparse.ArgumentParser(description="Run the AOSP percentage-lookup agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's concise answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": result.messages,  # This may include tool call traces
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
