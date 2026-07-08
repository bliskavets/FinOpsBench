import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_year_record,
    list_share_types,
    get_share_type_record,
    get_weighted_avg_shares,
    get_closing_price,
    get_equity_award_count,
)

# ---------------------------------------------------------------------------
# Wrap each helper with the @tool decorator so the agent can invoke them
# NOTE:   smolagents inspects the function *signature* **and** the docstring
#         to auto-generate a JSON schema.  Therefore every argument appearing
#         in the signature *must* be documented under an "Args:" section of
#         the docstring, otherwise a DocstringParsingException will be raised.
# ---------------------------------------------------------------------------


@_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of all fiscal years present in the database.

    Returns:
        List[int]: All fiscal years available in ascending order.
    """

    return list_available_years()


@_tool
def get_year_record_tool(year: int) -> Dict[str, Any]:
    """Retrieve the *years* table record for a given fiscal year.

    Args:
        year (int): Fiscal year of interest (e.g., 2014).

    Returns:
        Dict[str, Any]: Mapping with keys ``id`` and ``notes`` (empty dict if
        the year does not exist).
    """

    return get_year_record(year) or {}


@_tool
def list_share_types_tool() -> List[str]:
    """Return all share-type codes available in the database.

    Returns:
        List[str]: Share-type codes, e.g. ["BASIC", "DILUTED"].
    """

    return list_share_types()


@_tool
def get_share_type_record_tool(code: str) -> Dict[str, Any]:
    """Retrieve share-type information for the supplied *code*.

    Args:
        code (str): Share-type code (case-insensitive), e.g., "DILUTED".

    Returns:
        Dict[str, Any]: Mapping with keys ``id`` and ``description`` (empty
        dict if the code is not found).
    """

    return get_share_type_record(code) or {}


@_tool
def get_weighted_avg_shares_tool(year_id: int, share_type_id: int) -> Optional[float]:
    """Return the weighted-average shares outstanding for a (year, share-type).

    Args:
        year_id (int): Surrogate key from the *years* table.
        share_type_id (int): Surrogate key from the *share_types* table.

    Returns:
        Optional[float]: Shares outstanding in millions, or ``None`` if the
        combination is not present.
    """

    return get_weighted_avg_shares(year_id, share_type_id)


# ---------------------- Distraction / optional tools -----------------------


@_tool
def get_closing_price_tool(year: int) -> Optional[float]:
    """Return the company closing share price for *year* (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        Optional[float]: Closing price in USD.
    """

    return get_closing_price(year)


@_tool
def get_equity_award_count_tool(year: int) -> Optional[int]:
    """Return the count of equity awards outstanding for *year* (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        Optional[int]: Equity award count in thousands.
    """

    return get_equity_award_count(year)


# ---------------------------------------------------------------------------
# Helper – build an agent instance wired to all tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent with all finance-database tools wired in.

    Args:
        model_name (str): Chat model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional alternate API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to execute.
    """

    tool_objs: List[Tool] = [
        list_available_years_tool,
        get_year_record_tool,
        list_share_types_tool,
        get_share_type_record_tool,
        get_weighted_avg_shares_tool,
        # Distraction tools
        get_closing_price_tool,
        get_equity_award_count_tool,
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
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist its answer & verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env fallback applies)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if any)")
    parser.add_argument("--output", required=True, help="File to write agent's final answer (plain text)")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to write agent's full result (incl. messages & tool calls)",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent ------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # ToolCallingAgent.run() returns a ToolAgentResult object
    if hasattr(result, "output"):
        final_answer = str(result.output).strip()
        verbose_payload: Any = {
            "output": result.output,
            "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
        }
    else:  # fallback – should not happen but keeps script robust
        final_answer = str(result).strip()
        verbose_payload = {"output": final_answer, "messages": []}

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()