import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents dependencies ----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – available in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific pure-Python helpers imported from our augmented toolkit -----
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_share_classes_by_company,
    get_dividend_billions,
    sum_list,
    get_share_count,
    list_corporate_actions,
    convert_usd_to,
)

###############################################################################
# smolagents TOOL WRAPPERS                                                    #
# Each function *must* contain a Google-style docstring that documents every   #
# argument so that `smolagents` can auto-generate a JSON schema for the tool. #
###############################################################################

@_tool
def list_share_classes_by_company_tool(company_name: str) -> List[str]:
    """Return all share-class names for a company.

    Args:
        company_name: The exact (case-insensitive) company name to search for
            – e.g. "Visa Inc.".

    Returns:
        A list of share-class names that belong to *company_name*.
    """
    return list_share_classes_by_company(company_name)


@_tool
def get_dividend_billions_tool(class_series: str, fiscal_year: int) -> float:
    """Return the dividend (in billions of USD) for a share class / year.

    Args:
        class_series: Human-readable share-class name, for example
            "Class C Series II".
        fiscal_year: Four-digit fiscal year (e.g. 2008).

    Returns:
        Dividend amount already expressed in *billions* of USD.  If the class
        did not pay a dividend in the given year the value 0.0 is returned.
    """
    return get_dividend_billions(class_series, fiscal_year)


@_tool
def sum_list_tool(numbers: List[float]) -> float:
    """Sum a list of numbers.

    Args:
        numbers: A list of numeric values to add together.

    Returns:
        The arithmetic sum of *numbers*.
    """
    return sum_list(numbers)


# ----------------------------- Distractor tools -----------------------------

@_tool
def get_share_count_tool(class_series: str, fiscal_year: int) -> int:
    """Return the number of outstanding shares for a share class.

    Args:
        class_series: Share-class name (e.g. "Class A").
        fiscal_year: Four-digit fiscal year (e.g. 2008).

    Returns:
        The number of shares outstanding (integer).  This information is *not*
        required to answer the dividend question and is provided for
        distraction only.
    """
    return get_share_count(class_series, fiscal_year)


@_tool
def list_corporate_actions_tool(class_series: str) -> List[Dict[str, Any]]:
    """List recent corporate actions for a share class.

    Args:
        class_series: Share-class name.

    Returns:
        A chronologically-ordered list of dictionaries describing corporate
        actions (splits, buybacks, issuances, etc.).  Included solely as a
        distractor.
    """
    return list_corporate_actions(class_series)


@_tool
def convert_usd_to_tool(currency_code: str, amount_usd: float) -> float:
    """Convert an amount in USD to another currency.

    Args:
        currency_code: The 3-letter ISO currency code to convert into (e.g.
            "EUR").
        amount_usd: The amount expressed in US dollars.

    Returns:
        The *amount_usd* expressed in the target currency using a stored FX
        rate.  Not needed for the main task; provided as extra noise.
    """
    return convert_usd_to(currency_code, amount_usd)


# A flat list of all wrapped Tool objects for the agent ----------------------
TOOLS: List[Tool] = [
    list_share_classes_by_company_tool,
    get_dividend_billions_tool,
    sum_list_tool,
    # distractors -----------------------------------------------------------
    get_share_count_tool,
    list_corporate_actions_tool,
    convert_usd_to_tool,
]

# ---------------------------------------------------------------------------
# Helper to build the agent --------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture reasoning & tool calls for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Visa-dividend QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var also works)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose output (tool calls, reasoning)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Extract the final answer text (strip any whitespace)
    final_answer: str = agent_result.output.strip()

    # 4️⃣  Persist outputs --------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": agent_result.messages,  # list of chat / tool-call messages
    }
    # smolagents returns objects that are not JSON-serialisable by default.
    # We therefore coerce anything unknown to *str* so the dump succeeds.
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
