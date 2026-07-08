import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# 3rd-party – the lightweight agent framework
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – library must be present in eval container
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific *implementation* functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_segment_id,
    get_contract_term_years,
    get_annual_depreciation_change,
    to_absolute,
    list_all_segments,
    get_random_segment_example,
)

###############################################################################
# Tool wrappers (each decorated so the agent can discover & invoke them)
###############################################################################


@make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Return the internal numeric identifier assigned to *segment_name*.

    Args:
        segment_name: Human-readable name of the business segment (case-insensitive).

    Returns:
        Primary-key integer of the segment inside the database.
    """

    return get_segment_id(segment_name)


@make_tool
def get_contract_term_years_tool(segment_id: int, term_type: str = "standard_initial") -> int:
    """Fetch the contract term length (years) for the supplied *segment_id*.

    Args:
        segment_id: Numeric identifier obtained from ``get_segment_id_tool``.
        term_type:  Type of contract term requested (default: "standard_initial").

    Returns:
        Contract length expressed in **years**.
    """

    return get_contract_term_years(segment_id, term_type=term_type)


@make_tool
def get_annual_depreciation_change_tool(
    segment_id: int, adjustment_type: str = "increase_life_1_year"
) -> int:
    """Return the signed *annual* change in depreciation expense (millions USD).

    Args:
        segment_id: Numeric identifier of the segment.
        adjustment_type: Adjustment scenario (default: "increase_life_1_year").

    Returns:
        Signed integer – negative indicates a *decrease* in expense.
    """

    return get_annual_depreciation_change(segment_id, adjustment_type=adjustment_type)


@make_tool
def to_absolute_tool(value: int) -> int:
    """Convert *value* to its absolute magnitude.

    Args:
        value: Any signed integer.

    Returns:
        Non-negative integer ``abs(value)``.
    """

    return to_absolute(value)


# --- Convenience / distraction helpers (increase the action space) ---------


@make_tool
def list_all_segments_tool() -> List[str]:
    """List every business-segment name stored in the database."""

    return list_all_segments()


@make_tool
def get_random_segment_example_tool() -> str:
    """Return an arbitrary segment name (not required for the task)."""

    return get_random_segment_example()


###############################################################################
# Factory to assemble the agent with our toolset
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ``ToolCallingAgent`` wired to the depreciation-analysis tools."""

    tool_objs: List[Tool] = [
        get_segment_id_tool,
        get_contract_term_years_tool,
        get_annual_depreciation_change_tool,
        to_absolute_tool,
        list_all_segments_tool,
        get_random_segment_example_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,  # include intermediate reasoning in verbose output
    )


###############################################################################
# CLI entry-point – used by the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and store its outputs."""

    parser = argparse.ArgumentParser(description="Execute the depreciation-expense QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model id")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional alternative OpenAI API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & run the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)

    # ``result.output`` could be a string *or* an int, so coerce to str.
    final_answer: str = str(result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # For debugging: store the conversation & tool invocations.
    verbose_payload: dict[str, Any] = {
        "final_output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
