import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – `smolagents` must be installed in the runtime env.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _wrap_tool
except ImportError as exc:  # pragma: no cover – the eval infra installs it
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_in_range,
    list_non_us_subsidiary_ids,
    list_us_subsidiary_ids,
    get_earnings_for_subsidiary_year,
    get_country_name_for_subsidiary,
    compute_average_millions,
)

###############################################################################
# Wrap the raw Python functions so the LLM can invoke them via the Tool API.  #
###############################################################################

@_wrap_tool
def list_years_in_range_tool(start_year: int, end_year: int) -> List[int]:
    """Return fiscal years with undistributed-earnings records.

    Args:
        start_year: First fiscal year of interest (inclusive).
        end_year:   Last fiscal year of interest (inclusive).

    Returns:
        A list of years – ordered ascending – for which data exist between
        *start_year* and *end_year* (inclusive).
    """
    return list_years_in_range(start_year, end_year)


@_wrap_tool
def list_non_us_subsidiary_ids_tool() -> List[int]:
    """Return IDs of *non-U.S.* subsidiaries that are currently active.

    Returns:
        A list of integer subsidiary IDs whose country is **not** the United
        States.
    """
    return list_non_us_subsidiary_ids()


@_wrap_tool
def list_us_subsidiary_ids_tool() -> List[int]:
    """Return IDs of active *U.S.* subsidiaries (mainly for filtering).

    Returns:
        A list of integer subsidiary IDs whose country *is* the United States.
    """
    return list_us_subsidiary_ids()


@_wrap_tool
def get_earnings_for_subsidiary_year_tool(subsidiary_id: int, year: int) -> float:
    """Fetch undistributed earnings (in millions) for one subsidiary/year.

    Args:
        subsidiary_id: The integer ID of the subsidiary.
        year:           Fiscal year for which to retrieve the earnings figure.

    Returns:
        Undistributed earnings expressed in **millions of USD**.
    """
    return get_earnings_for_subsidiary_year(subsidiary_id, year)


@_wrap_tool
def get_country_name_for_subsidiary_tool(subsidiary_id: int) -> str:
    """Return the country name associated with a subsidiary ID.

    Args:
        subsidiary_id: The integer ID of the subsidiary.

    Returns:
        Country name (e.g., "Canada", "Germany").
    """
    return get_country_name_for_subsidiary(subsidiary_id)


@_wrap_tool
def compute_average_millions_tool(values: List[float]) -> float:
    """Compute an arithmetic mean and round to one decimal place.

    Args:
        values: A list of numeric values expressed in millions.

    Returns:
        The average of *values*, rounded to one decimal place (still millions).
    """
    return compute_average_millions(values)


# All tools exposed to the agent ------------------------------------------------
TOOLS: List[Tool] = [
    list_years_in_range_tool,
    list_non_us_subsidiary_ids_tool,
    list_us_subsidiary_ids_tool,
    get_earnings_for_subsidiary_year_tool,
    get_country_name_for_subsidiary_tool,
    compute_average_millions_tool,
]

# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent backed by an OpenAI-compatible model.
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the ToolCallingAgent wired to our financial-database tools.

    Args:
        model_name: Identifier for the chat model (e.g., ``gpt-3.5-turbo-0613``).
        api_key:    API key for the OpenAI-compatible endpoint.
        api_base:   Optional custom API base URL (e.g., Azure).

    Returns:
        A configured ``ToolCallingAgent`` ready for inference.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Snap-on financial QA agent (tool calling).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full reasoning & tool-call history.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI compatible).")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL (e.g., Azure endpoint).")

    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent -------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # result is an AgentResult object
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer + "\n", encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
