import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party imports (available in the evaluation image)                     
# ---------------------------------------------------------------------------
from smolagents.models import OpenAIModel  # type: ignore
from smolagents import ToolCallingAgent   # type: ignore
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset        
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_subsidiaries,
    get_ownership_percentage,
    get_revenues,
    get_shareholders_equity,
    get_operating_income,
    get_risk_rating,
)

###############################################################################
#   Wrap each helper as a *smolagents* Tool with fully-specified docstrings   #
###############################################################################

@_make_tool
def list_all_subsidiaries_tool() -> List[str]:
    """List every subsidiary stored in the finance database.

    Returns:
        A list of subsidiary names (strings).
    """
    return list_all_subsidiaries()


@_make_tool
def get_ownership_percentage_tool(subsidiary_name: str) -> float:
    """Return AES’s ownership percentage in a subsidiary.

    Args:
        subsidiary_name: The exact *name* of the subsidiary (case-sensitive).

    Returns:
        The economic ownership percentage held by AES (e.g., 49.6).
    """
    return get_ownership_percentage(subsidiary_name)


@_make_tool
def get_revenues_tool(subsidiary_name: str, year: int) -> float:
    """Fetch revenues for a subsidiary in a given fiscal year.

    Args:
        subsidiary_name: Name of the subsidiary.
        year: Four-digit fiscal year (e.g., 2000).

    Returns:
        Revenues expressed in millions of U.S. dollars.
    """
    return get_revenues(subsidiary_name, year)


@_make_tool
def get_shareholders_equity_tool(subsidiary_name: str, year: int) -> float:
    """Fetch shareholders’ equity for a subsidiary in a given year.

    Args:
        subsidiary_name: Name of the subsidiary.
        year: Four-digit fiscal year (e.g., 2000).

    Returns:
        Shareholders’ equity in millions of U.S. dollars.
    """
    return get_shareholders_equity(subsidiary_name, year)

# ---------------------------------------------------------------------------
# Distraction / supplementary tools (not required by the optimal solution)  
# ---------------------------------------------------------------------------

@_make_tool
def get_operating_income_tool(subsidiary_name: str, year: int) -> float:
    """Return operating income (noise field) for a subsidiary.

    Args:
        subsidiary_name: Name of the subsidiary.
        year: Four-digit fiscal year.

    Returns:
        Operating income in millions of U.S. dollars.
    """
    return get_operating_income(subsidiary_name, year)


@_make_tool
def get_risk_rating_tool(subsidiary_name: str, year: int) -> str:
    """Return a credit-style risk rating for a subsidiary.

    Args:
        subsidiary_name: Name of the subsidiary.
        year: Four-digit fiscal year.

    Returns:
        A short string such as "BBB" or "A-".
    """
    return get_risk_rating(subsidiary_name, year)


# All tools provided to the agent
ALL_TOOLS = [
    list_all_subsidiaries_tool,
    get_ownership_percentage_tool,
    get_revenues_tool,
    get_shareholders_equity_tool,
    get_operating_income_tool,  # noise
    get_risk_rating_tool,       # noise
]

# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent                                         
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401
    """Create and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Chat-model identifier understood by *smolagents* (e.g., "gpt-3.5-turbo-0613").
        api_key: Provider API key (can be `None` if the environment already contains credentials).
        api_base: Optional non-default base URL for the API.

    Returns:
        An initialised ToolCallingAgent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=15,
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point                                                            
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – script runner
    """Run the LLM agent with the provided system prompt and store its outputs."""

    parser = argparse.ArgumentParser(description="Run the AES financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the model API")
    parser.add_argument("--output", required=True, help="File to write the agent’s final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning / tool-call trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run it
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract final answer (robust to different result shapes)
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 4️⃣  Persist plain answer
    Path(args.output).write_text(final_answer.strip())

    # 5️⃣  Persist verbose trace for debugging
    verbose_payload = {
        "output": final_answer,
        "messages": getattr(result, "messages", []),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
