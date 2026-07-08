import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as smol_tool
except ImportError as exc:  # pragma: no cover – provided by the eval runner
    raise ImportError(
        "The `smolagents` package is required to run the agent. "
        "Install it via `pip install smolagents`.  Original error: " + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific primitives coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_regions,
    get_average_advances,
    sum_numbers,
    percentage_change,
    get_average_advances_all_regions,
    get_long_term_debt,
)

###############################################################################
#  Wrapper helpers – they are decorated with `@smol_tool` so that smolagents
#  can expose them to the language-model agent.
###############################################################################


@smol_tool
def list_regions_tool() -> List[str]:
    """Return every region name present in the database."""

    return list_regions()


@smol_tool
def get_average_advances_tool(region: str, year: int) -> float:
    """Return the average short-duration advances.

    Args:
        region: Region identifier, e.g. "us" or "non-us" (case-insensitive).
        year:   Calendar year (for example, 2013).

    Returns:
        Average advances expressed in *millions* of USD.
    """

    return get_average_advances(region, year)


@smol_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of the supplied numeric *values*.

    Args:
        values: A list of numbers to add together.

    Returns:
        The numeric sum of *values*.
    """

    return sum_numbers(values)


@smol_tool
def percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer (numerator) figure.
        old_value: The baseline (denominator) figure.
        decimals:  Number of decimal places in the formatted result (default: 1).

    Returns:
        A string such as "3.1%".
    """

    return percentage_change(new_value, old_value, decimals)


# ---------------------------------------------------------------------------
#  Extra / distractor tools – exposed to increase the search space.
# ---------------------------------------------------------------------------


@smol_tool
def get_average_advances_all_regions_tool(year: int) -> float:
    """Return the *average across regions* for a given *year* (decoy).

    Args:
        year: Calendar year.

    Returns:
        The average (not total) advances across **all** regions, in millions USD.
    """

    return get_average_advances_all_regions(year)


@smol_tool
def get_long_term_debt_tool(year: int) -> float:
    """Return the long-term-debt amount for *year* (noise).

    Args:
        year: Calendar year.

    Returns:
        Long-term debt, billions USD.
    """

    return get_long_term_debt(year)


###############################################################################
#  Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all available tools.

    Args:
        model_name: Identifier of the chat model to use (OpenAI semantics).
        api_key:    API key for the model provider (falls back to env vars).
        api_base:   Alternative base URL (Azure / self-hosted endpoints).

    Returns:
        A ready-to-run ToolCallingAgent instance.
    """

    tool_objects = [
        list_regions_tool,
        get_average_advances_tool,
        sum_numbers_tool,
        percentage_change_tool,
        get_average_advances_all_regions_tool,
        get_long_term_debt_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # verbose for easier debugging
        return_full_result=True,
    )


###############################################################################
#  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and persist results."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI chat completion")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can also be set via env var)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Create the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run!
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist results expected by the evaluator
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Full trace in JSON for debugging / transparency
    trace_payload = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
