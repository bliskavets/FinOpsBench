import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tools
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required at runtime. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (import from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions,
    get_ownership_details,
    get_cash_consideration,
    list_acquisition_locations,
    compute_implied_total_value,
    list_sellers_by_year,
)

_tool = tools.tool  # shorthand alias for decorator

################################################################################
# Tool-wrapper definitions                                                     #
################################################################################

@_tool
def list_acquisitions_tool(month: int, year: int) -> List[Dict]:
    """Return acquisitions announced in the specified calendar month and year.

    Args:
        month: Calendar month (1 = January … 12 = December).
        year: Four-digit calendar year (e.g. 2010).

    Returns:
        A list of dictionaries with keys ``id``, ``target`` and ``announce_date``.
    """
    return list_acquisitions(month, year)


@_tool
def get_ownership_details_tool(acquisition_id: int) -> Dict:
    """Fetch the ownership block for a single acquisition.

    Args:
        acquisition_id: The numeric identifier of the acquisition (obtained via
            ``list_acquisitions``).

    Returns:
        Dict containing ``percent_acquired`` (float) and ``seller`` (str).
    """
    return get_ownership_details(acquisition_id)


@_tool
def get_cash_consideration_tool(acquisition_id: int, convert_to_usd: bool = True) -> Dict:
    """Return the cash consideration paid for an acquisition.

    Args:
        acquisition_id: Identifier of the acquisition row.
        convert_to_usd: When ``True`` (default) any non-USD amount is converted
            to USD using a fixed illustrative FX table.

    Returns:
        Dict with keys ``amount_millions`` (float) and ``currency`` (str).
    """
    return get_cash_consideration(acquisition_id, convert_to_usd=convert_to_usd)


@_tool
def list_acquisition_locations_tool(acquisition_id: int) -> List[str]:
    """List geographic locations recorded for the acquisition.

    Args:
        acquisition_id: Identifier obtained from ``list_acquisitions``.

    Returns:
        List of location strings in the format "Country, Region, City" (some
        components may be empty).
    """
    return list_acquisition_locations(acquisition_id)


@_tool
def compute_implied_total_value_tool(cash_consideration_musd: float, percent_acquired: float) -> float:
    """Compute the implied 100-percent enterprise value for a transaction.

    Args:
        cash_consideration_musd: Cash paid expressed in **millions** of USD.
        percent_acquired: Equity stake acquired (e.g. 65.0 for 65 %).

    Returns:
        The implied total value of the business (USD millions).
    """
    return compute_implied_total_value(cash_consideration_musd, percent_acquired)


@_tool
def list_sellers_by_year_tool(year: int) -> List[str]:
    """Return seller names for acquisitions announced during a year.

    Args:
        year: Four-digit calendar year (e.g. 2010).

    Returns:
        Alphabetically sorted list of distinct seller names (may be empty).
    """
    return list_sellers_by_year(year)


################################################################################
# Helper – assemble the ToolCallingAgent                                      #
################################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and wire-up the ToolCallingAgent instance."""

    tool_objects = [
        list_acquisitions_tool,
        get_ownership_details_tool,
        get_cash_consideration_tool,
        list_acquisition_locations_tool,
        compute_implied_total_value_tool,
        list_sellers_by_year_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        return_full_result=True,
    )
    return agent


################################################################################
# CLI entry-point                                                              #
################################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the Ball-Corp acquisition QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent trace & messages")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name compatible with smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the chosen LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional non-default API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build agent & run
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    answer_text = result.output.strip()

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(answer_text)

    # 4️⃣  Persist verbose trace (messages converted to strings for JSON)
    verbose_payload = {
        "answer": answer_text,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()