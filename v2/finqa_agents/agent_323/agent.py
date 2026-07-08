import argparse
import json
from pathlib import Path
from typing import Optional, Union, List

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval runtime
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_region_alias,
    get_region_acres,
    get_total_company_acres,
    calculate_percentage,
    list_all_region_aliases,
    get_average_acres,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################
# Each wrapper is decorated with `@tool` from *smolagents*, which expects the
# docstring to explicitly describe **every** argument (`Args:` section or
# equivalent).  Missing parameter descriptions will raise an exception during
# JSON-schema generation — this was the root cause of the previous failure.
###############################################################################

@_make_tool
def resolve_region_alias_tool(name: str) -> int:
    """Resolve a free-form region *name* (alias or canonical) to its numeric
    ``region_id``.

    Args:
        name: Any recognised region name or alias (e.g. "USA", "u.s.").

    Returns:
        The internal integer ``region_id`` corresponding to *name*.
    """
    return resolve_region_alias(name)


@_make_tool
def get_region_acres_tool(region_identifier: Union[int, str], year: int) -> int:
    """Return net undeveloped acres (in thousands) for a region and year.

    Args:
        region_identifier: Either a numeric ``region_id`` *or* any recognised
            alias / canonical name such as "u.s.".
        year: Four-digit fiscal year (e.g. 2015).

    Returns:
        Net undeveloped acres expressed in **thousands** of acres.
    """
    return get_region_acres(region_identifier, year)


@_make_tool
def get_total_company_acres_tool(year: int) -> int:
    """Return the company-wide total undeveloped acres for *year*.

    Args:
        year: Four-digit fiscal year (e.g. 2015).

    Returns:
        Total undeveloped acres (in thousands) for the entire company.
    """
    return get_total_company_acres(year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute ``part / whole × 100`` and format as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to round to (default = 1).

    Returns:
        Percentage as a string with the specified precision, e.g. "9.2%".
    """
    return calculate_percentage(part, whole, decimals)


# -----------------------------  Distractor tools  -----------------------------
@_make_tool
def list_all_region_aliases_tool(region_name: str) -> List[str]:
    """List every alias registered for a canonical *region_name*.

    Args:
        region_name: Canonical region name, such as "u.s.".

    Returns:
        A list of aliases (lower-case strings) for the region.
    """
    return list_all_region_aliases(region_name)


@_make_tool
def get_average_acres_tool(region: str, start_year: int, end_year: int) -> float:
    """Return the average undeveloped acres for *region* across a year range.

    Args:
        region: Any recognised region alias or canonical name.
        start_year: First year in the interval (inclusive).
        end_year: Last year in the interval (inclusive).

    Returns:
        Average undeveloped acres (in thousands) over the specified interval.
    """
    return get_average_acres(region, start_year, end_year)

###############################################################################
#                            Agent construction                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ``ToolCallingAgent`` wired to all
    public tools defined above.

    Args:
        model_name: Identifier of the chat model to use (OpenAI format).
        api_key: API key for the provider (if required).
        api_base: Optional alternative API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for inference.
    """

    tool_registry = [
        resolve_region_alias_tool,
        get_region_acres_tool,
        get_total_company_acres_tool,
        calculate_percentage_tool,
        list_all_region_aliases_tool,  # distractor
        get_average_acres_tool,        # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,           # bounded search depth
        verbosity_level=20,     # surface tool calls in verbose log
        return_full_result=True,
    )

###############################################################################
#                               CLI interface                                 #
###############################################################################

def main() -> None:  # noqa: D401 – imperative CLI
    """Entry-point executed by the evaluation harness.

    It reads the system prompt, runs the LLM agent and writes:
      • the *final answer* to ``--output``
      • the *detailed reasoning & tool calls* to ``--output_verbose`` (JSON)
    """

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call transcript")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # *smolagents* returns either a plain string or an object with `.output`
    if isinstance(agent_result, str):
        final_answer = agent_result.strip()
        reasoning_messages = []
    else:
        final_answer = str(agent_result.output).strip()
        reasoning_messages = agent_result.messages  # type: ignore[attr-defined]

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps({"output": final_answer, "messages": reasoning_messages}, default=str))


if __name__ == "__main__":
    main()
