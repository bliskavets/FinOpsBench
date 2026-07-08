import argparse
import json
from pathlib import Path
from typing import List, Optional

# ─────────────────────────────────────────────────────────────────────────────
# 1. Third-party dependency (present in the evaluation environment)
# ─────────────────────────────────────────────────────────────────────────────
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be available in the execution "
        "environment. Install it via `pip install smolagents`."
    ) from exc

# ─────────────────────────────────────────────────────────────────────────────
# 2. Domain-specific business-logic functions (our augmented toolbox)
# ─────────────────────────────────────────────────────────────────────────────
from tools_augmented import (
    get_award_type_id_by_name,
    get_status_id_by_name,
    get_award_count,
    get_weighted_avg_fair_value,
    multiply_numbers,
    list_all_award_types,
    list_years_for_award_type,
)

###############################################################################
# 3.  Wrap the callables as *smolagents* Tools – docstrings follow the Google
#     style expected by the library's automatic JSON-schema generator.
###############################################################################


@_make_tool
def get_award_type_id_by_name_tool(type_name: str) -> int:
    """Return the internal identifier for a given award-type name.

    Args:
        type_name: Award-type name such as ``"restricted_stock"`` or
            ``"stock_option"``.

    Returns:
        The primary-key identifier for the requested award type.
    """

    return get_award_type_id_by_name(type_name)


@_make_tool
def get_status_id_by_name_tool(status_name: str) -> int:
    """Return the internal identifier for a given award status.

    Args:
        status_name: Award status – e.g. ``"unvested"``, ``"vested"`` or
            ``"forfeited"``.

    Returns:
        The primary-key identifier for the requested status.
    """

    return get_status_id_by_name(status_name)


@_make_tool
def get_award_count_tool(year: int, award_type_id: int, status_id: int) -> int:
    """Return the count of awards for the specified key.

    Args:
        year: Fiscal year-end (for example ``2009``).
        award_type_id: Identifier obtained via
            :pyfunc:`get_award_type_id_by_name_tool`.
        status_id: Identifier obtained via :pyfunc:`get_status_id_by_name_tool`.

    Returns:
        Number of awards matching the criteria.
    """

    return get_award_count(year, award_type_id, status_id)


@_make_tool
def get_weighted_avg_fair_value_tool(year: int, award_type_id: int, status_id: int) -> float:
    """Return the weighted-average grant-date fair value (USD per award).

    Args:
        year: Fiscal year-end.
        award_type_id: Award-type identifier.
        status_id: Status identifier.

    Returns:
        Weighted-average fair value in US dollars.
    """

    return get_weighted_avg_fair_value(year, award_type_id, status_id)


@_make_tool
def multiply_numbers_tool(a: float, b: float) -> float:
    """Multiply two numeric values.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        The product ``a * b`` as a float.
    """

    return multiply_numbers(a, b)

###############################################################################
# 4.  Optional / exploratory helpers – not required for the optimal solution.
###############################################################################


@_make_tool
def list_all_award_types_tool() -> List[str]:
    """Return the list of award-type names available in the database.

    Returns:
        Award-type names sorted by internal identifier.
    """

    return list_all_award_types()


@_make_tool
def list_years_for_award_type_tool(award_type_name: str) -> List[int]:
    """Return fiscal years for which any data exists for the given award type.

    Args:
        award_type_name: Name such as ``"restricted_stock"``.

    Returns:
        Sorted list of fiscal-year ends.
    """

    return list_years_for_award_type(award_type_name)

###############################################################################
# 5.  Factory for the ToolCallingAgent instance
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Chat-model identifier compatible with the OpenAI API
            format (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: Secret key for the model provider.
        api_base: Optional alternative base URL for the API endpoint.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        get_award_type_id_by_name_tool,
        get_status_id_by_name_tool,
        get_award_count_tool,
        get_weighted_avg_fair_value_tool,
        multiply_numbers_tool,
        list_all_award_types_tool,
        list_years_for_award_type_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # high verbosity useful for debugging
        return_full_result=True,
    )

###############################################################################
# 6.  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and save its answer plus reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # smolagents ≥0.2 returns a rich object; handle gracefully for older versions
    if hasattr(agent_result, "output"):
        final_answer = str(agent_result.output).strip()
        verbose_payload = {
            "output": agent_result.output,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
            ],
        }
    else:  # pragma: no cover – fallback for very old smolagents
        final_answer = str(agent_result).strip()
        verbose_payload = {"output": final_answer, "messages": []}

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
