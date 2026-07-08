import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency :  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator helper
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it via:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_instruments,
    get_instrument_id,
    get_fiscal_year_id,
    fetch_one_day_var,
    compute_difference,
    get_random_commentary,
)

###############################################################################
# Wrapper helpers – expose each Python callable as a JSON-schema tool
###############################################################################

@tool
def list_available_instruments_tool() -> List[str]:
    """List every instrument name stored in the database.

    Returns:
        List[str]: Alphabetically-sorted instrument names.
    """
    return list_available_instruments()


@tool
def get_instrument_id_tool(instrument_name: str) -> int:
    """Translate *instrument_name* to the corresponding internal identifier.

    Args:
        instrument_name (str): Descriptive name, e.g. "interest rate instruments".

    Returns:
        int: Primary-key value from the *instrument_type* table.
    """
    return get_instrument_id(instrument_name)


@tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the database identifier for a fiscal year.

    Args:
        year (int): Four-digit fiscal year (e.g. 2018).

    Returns:
        int: Primary-key value from the *fiscal_year* table.
    """
    return get_fiscal_year_id(year)


@tool
def fetch_one_day_var_tool(instrument_id: int, fiscal_year_id: int) -> float:
    """Fetch the one-day VaR fair-value impact for a given instrument/year.

    Args:
        instrument_id (int): Identifier produced by ``get_instrument_id_tool``.
        fiscal_year_id (int): Identifier produced by ``get_fiscal_year_id_tool``.

    Returns:
        float: Fair-value impact expressed in millions of USD.
    """
    return fetch_one_day_var(instrument_id, fiscal_year_id)


@tool
def compute_difference_tool(new_value: float, old_value: float) -> float:
    """Compute *new_value − old_value* rounded to one decimal place.

    Args:
        new_value (float): Most-recent figure (e.g. 2018).
        old_value (float): Prior-year figure (e.g. 2017).

    Returns:
        float: Difference rounded to 0.1 precision.
    """
    return compute_difference(new_value, old_value)


@tool
def get_random_commentary_tool(instrument_name: str) -> str:
    """Retrieve a random qualitative remark (pure distraction).

    Args:
        instrument_name (str): Name of the instrument category.

    Returns:
        str: A randomly-selected commentary line.
    """
    return get_random_commentary(instrument_name)

###############################################################################
# Build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to our tools."""

    registered_tools = [
        list_available_instruments_tool,
        get_instrument_id_tool,
        get_fiscal_year_id_tool,
        fetch_one_day_var_tool,
        compute_difference_tool,
        get_random_commentary_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=registered_tools,
        model=model,
        max_steps=12,
        verbosity_level=0,  # concise stdout; detailed trace stored separately
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-risk QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist results
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
