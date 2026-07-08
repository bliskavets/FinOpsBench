import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents – the evaluation environment is expected to provide the package
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    find_company_id,
    list_ipos_for_company,
    list_usage_events_for_ipo,
    get_usage_amount_billions,
    get_net_proceeds_for_ipo,
    search_usage_events,
    compute_percentage,
)

###############################################################################
# ░░░  W R A P P E R   T O O L S  ░░░                                          #
###############################################################################
# Each wrapper is decorated with @tool so that smolagents can expose it to the
# LLM.  IMPORTANT: The decorator expects fully-formed Google-style docstrings
# with *descriptions for every argument* – otherwise a DocstringParsingException
# is raised at import-time.                                                    #
###############################################################################


@_tool
def list_all_companies_tool() -> List[Dict[str, Any]]:
    """Return identifiers and names of every company in the dataset.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``company_id`` (int) and
            ``name`` (str).
    """
    return list_all_companies()


@_tool
def find_company_id_tool(name_substring: str) -> Optional[int]:
    """Find the *company_id* whose name contains ``name_substring``.

    Args:
        name_substring (str): Case-insensitive substring to look for in company
            names (e.g. ``"visa"``).

    Returns:
        Optional[int]: Numeric identifier of the first alphabetical match, or
            ``None`` when no company name matches.
    """
    return find_company_id(name_substring)


@_tool
def list_ipos_for_company_tool(company_id: int) -> List[Dict[str, Any]]:
    """List IPO records that belong to the specified company.

    Args:
        company_id (int): Identifier obtained from ``list_all_companies`` or
            ``find_company_id``.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``ipo_id`` (int), ``ipo_date``
            (str, ISO), and ``net_proceeds_billions`` (float).
    """
    return list_ipos_for_company(company_id)


@_tool
def list_usage_events_for_ipo_tool(ipo_id: int) -> List[Dict[str, Any]]:
    """Enumerate proceeds-usage events for a given IPO.

    Args:
        ipo_id (int): IPO identifier obtained from ``list_ipos_for_company``.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``usage_id`` (int) and
            ``description`` (str).
    """
    return list_usage_events_for_ipo(ipo_id)


@_tool
def get_usage_amount_billions_tool(usage_id: int) -> float:
    """Return the monetary amount (in *billions USD*) of the usage event.

    Args:
        usage_id (int): Identifier obtained from
            ``list_usage_events_for_ipo``.

    Returns:
        float: Amount in billions of USD.  Out-flows are negative.
    """
    return get_usage_amount_billions(usage_id)


@_tool
def get_net_proceeds_for_ipo_tool(ipo_id: int) -> float:
    """Return total net proceeds (in billions USD) for the specified IPO.

    Args:
        ipo_id (int): IPO identifier.

    Returns:
        float: Net proceeds in billions of USD.
    """
    return get_net_proceeds_for_ipo(ipo_id)


@_tool
def search_usage_events_tool(company_id: int, keyword: str) -> List[int]:
    """Search usage events of *company_id* whose description contains keyword.

    Args:
        company_id (int): Company identifier.
        keyword (str): Case-insensitive substring to search for (e.g.
            ``"escrow"``).

    Returns:
        List[int]: A list of ``usage_id`` values whose description matched.
    """
    return search_usage_events(company_id, keyword)


@_tool
def compute_percentage_tool(part: float, total: float, absolute_value: bool = True) -> str:
    """Compute ``part / total × 100`` and format as percentage string.

    Args:
        part (float): Numerator value.
        total (float): Denominator value.
        absolute_value (bool, optional): Whether to use ``abs(part)`` before the
            calculation.  Defaults to ``True`` because cash out-flows are stored
            as negative numbers.

    Returns:
        str: Formatted percentage with one-decimal precision, e.g. ``"15.7%"``.
    """
    return compute_percentage(part, total, absolute_value)

###############################################################################
# ░░░  A G E N T   B U I L D E R  ░░░                                          #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to the wrappers above.

    Args:
        model_name (str): Name of the OpenAI-compatible chat model.
        api_key (Optional[str]): API key.  Falls back to env vars if ``None``.
        api_base (Optional[str]): Alternative base URL for OpenAI-compatible API.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tools = [
        list_all_companies_tool,
        find_company_id_tool,
        list_ipos_for_company_tool,
        list_usage_events_for_ipo_tool,
        get_usage_amount_billions_tool,
        get_net_proceeds_for_ipo_tool,
        search_usage_events_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,       # more than enough for this task
        verbosity_level=20, # enable tool-call traces for debugging
        return_full_result=True,
    )

###############################################################################
# ░░░  C L I  ░░░                                                              #
###############################################################################

def main() -> None:  # noqa: D401
    """CLI entry-point: run the agent and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the Visa IPO QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool-call trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var fallback works too).")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL.")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # result.messages may contain pydantic objects – convert to serialisable form
    serialisable_messages = [
        m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
    ]
    Path(args.output_verbose).write_text(
        json.dumps({"answer": final_answer, "messages": serialisable_messages}, indent=2)
    )


if __name__ == "__main__":
    main()
