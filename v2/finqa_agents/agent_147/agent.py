import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (expected to exist in the evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but is not available in the runtime environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain logic – import the business helpers that talk to our SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_period_labels,
    get_asset_types_for_period,
    get_rent_obligation,
    get_sublease_income,
    calc_percentage,
    get_parent_company_guarantee,
    random_finance_tip,
)

###############################################################################
# Tool wrappers – we expose the underlying Python functions to the LLM agent
# via smolagents' `@tool` decorator.  **Every** parameter must be documented
# in the docstring (Args: …) so that smolagents can auto-generate a JSON schema.
###############################################################################


@make_tool
def list_period_labels_tool() -> List[str]:
    """Return all period labels present in the lease database.

    Returns:
        A list of period labels (for example ["2008", "2009", …]).
    """

    return list_period_labels()


@make_tool
def get_asset_types_for_period_tool(period_label: str) -> List[str]:
    """Return the asset types that have both obligation *and* sub-lease data.

    Args:
        period_label: The period whose asset types you want to list (e.g.,
            "2008" or "2013 and thereafter").

    Returns:
        A list of asset-type strings such as ["office", "equipment"].
    """

    return get_asset_types_for_period(period_label)


@make_tool
def get_rent_obligation_tool(period_label: str, asset_type: Optional[str] = None) -> float:
    """Fetch rent obligations for a period.

    Args:
        period_label: The target period (e.g., "2008").
        asset_type: Optional asset type (e.g., "office").  If omitted, the
            function returns the **total** obligation across all asset types.

    Returns:
        The rent obligation in millions of USD.
    """

    return get_rent_obligation(period_label, asset_type=asset_type)


@make_tool
def get_sublease_income_tool(period_label: str, asset_type: Optional[str] = None) -> float:
    """Fetch the absolute sub-lease rental income for a period.

    Args:
        period_label: The target period (e.g., "2008").
        asset_type: Optional asset type.  If omitted, returns the **total**
            across all asset types.

    Returns:
        The sub-lease rental income in millions of USD.
    """

    return get_sublease_income(period_label, asset_type=asset_type)


@make_tool
def calc_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Calculate a percentage string.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        decimals: Number of decimal places to include in the formatted result.

    Returns:
        A human-readable percentage string such as "12.6%".
    """

    return calc_percentage(part, whole, decimals=decimals)


###############################################################################
# Supplementary / distraction tools (they still need proper docstrings!)
###############################################################################


@make_tool
def get_parent_company_guarantee_tool(year: int) -> float:
    """Return the parent-company guarantee amount for a fiscal year.

    Args:
        year: Fiscal year of interest (e.g., 2007).

    Returns:
        The guarantee amount in millions of USD.
    """

    return get_parent_company_guarantee(year)


@make_tool
def random_finance_tip_tool() -> str:
    """Return a random trivia sentence about lease accounting.

    Returns:
        A single-sentence trivia string.
    """

    return random_finance_tip()


###############################################################################
# Utility to construct the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a smolagents ToolCallingAgent wired to the above tools.

    Args:
        model_name: The chat-model identifier, e.g. "gpt-3.5-turbo-0613".
        api_key: API key for the model provider (OpenAI-compatible).
        api_base: Optional custom API base.

    Returns:
        A configured ToolCallingAgent instance ready for `.run(prompt)`.
    """

    tools: List[Tool] = [
        list_period_labels_tool,
        get_asset_types_for_period_tool,
        get_rent_obligation_tool,
        get_sublease_income_tool,
        calc_percentage_tool,
        # Distractors
        get_parent_company_guarantee_tool,
        random_finance_tip_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point – read system prompt, run agent, persist outputs
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt txt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI-compatible LLM")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the prompt that frames the task for the LLM.
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent and execute.
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist the outputs.
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # For verbose diagnostics we store the assistant messages & tool calls.
    verbose_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()