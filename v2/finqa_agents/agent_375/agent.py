import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific, low-level Python helpers (imported from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    get_segment_id,
    list_accounts,
    get_account_id,
    get_segment_account_value,
    calculate_percentage_increase,
    format_percentage,
    get_macroeconomic_indicator,  # <- distraction tool
)

# ---------------------------------------------------------------------------
# Wrap each helper in a @tool so the LLM can invoke it.  **Every docstring now
# contains explicit descriptions for *all* parameters**, which is mandatory for
# smolagents' JSON-schema extraction.
# ---------------------------------------------------------------------------


@make_tool
def list_segments_tool() -> List[str]:
    """Return all business-segment names recorded in the database.

    Returns:
        List[str]: A list with every segment name (e.g. ["Utility", "Parent & Other"]).
    """
    return list_segments()


@make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Convert a human-readable segment name to its internal numeric identifier.

    Args:
        segment_name (str): The exact name of the segment (case-sensitive), e.g.
            "Utility" or "Non-Utility Nuclear".

    Returns:
        int: The primary-key ID corresponding to *segment_name*.
    """
    return get_segment_id(segment_name)


@make_tool
def list_accounts_tool() -> List[str]:
    """List every financial-statement account stored in the reference table.

    Returns:
        List[str]: All account names, such as ["Other Income", "Interest Charges"].
    """
    return list_accounts()


@make_tool
def get_account_id_tool(account_name: str) -> int:
    """Convert an account name to its numeric identifier.

    Args:
        account_name (str): The name of the account, e.g. "Other Income".

    Returns:
        int: The primary-key ID for *account_name*.
    """
    return get_account_id(account_name)


@make_tool
def get_segment_account_value_tool(segment_id: int, account_id: int, year: int) -> float:
    """Fetch the monetary amount (in millions USD) for a segment/account/year tuple.

    Args:
        segment_id (int): ID obtained via ``get_segment_id_tool``.
        account_id (int): ID obtained via ``get_account_id_tool``.
        year (int): Fiscal year of interest (e.g. 2005).

    Returns:
        float: The amount expressed in **millions** of U.S. dollars.
    """
    return get_segment_account_value(segment_id, account_id, year)


@make_tool
def calculate_percentage_increase_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage increase from *old_value* to *new_value*.

    Args:
        old_value (float): The baseline value.
        new_value (float): The updated value.

    Returns:
        float: Percentage change, i.e. ``(new − old) / old × 100``.
    """
    return calculate_percentage_increase(old_value, new_value)


@make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage as a string with a trailing percent sign.

    Args:
        value (float): Raw percentage value (e.g. 40.5123).
        decimals (int, optional): Number of decimal places to retain. Defaults to 1.

    Returns:
        str: Formatted percentage, such as "40.5%".
    """
    return format_percentage(value, decimals)


@make_tool
def get_macroeconomic_indicator_tool(indicator: str, year: int) -> float:
    """Return a macro-economic indicator (mostly irrelevant – distraction).

    Args:
        indicator (str): Name of the indicator, e.g. "CPI YoY%".
        year (int): Calendar year.

    Returns:
        float: The indicator's numeric value.
    """
    return get_macroeconomic_indicator(indicator, year)


# ---------------------------------------------------------------------------
# Helper for building a ToolCallingAgent wired to the above utilities.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent with every registered tool.

    Args:
        model_name (str, optional): OpenAI chat-model identifier.
        api_key (Optional[str], optional): OpenAI API key.
        api_base (Optional[str], optional): Alternate base URL for API requests.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tool_objects = [
        list_segments_tool,
        get_segment_id_tool,
        list_accounts_tool,
        get_account_id_tool,
        get_segment_account_value_tool,
        calculate_percentage_increase_tool,
        format_percentage_tool,
        get_macroeconomic_indicator_tool,  # intentionally noisy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # ample for this task
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point: run the agent, capture the answer & the verbose trace.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract the final answer and persist artefacts
    final_answer: str = result.output.strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()