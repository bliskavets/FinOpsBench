import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – the evaluation runner is expected to provide
# `smolagents`.  We fail loudly with a helpful hint if it is missing.
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents` before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our *augmented* tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    get_maturity_amount_for_instrument,
    get_total_debt_maturities,
    list_year_buckets_for_instrument,
    get_total_distractor_debt,
)

###############################################################################
# TOOL WRAPPERS – expose DB helpers to the language-model agent
###############################################################################


@_tool
def list_all_instruments_tool() -> List[Tuple[int, str, str]]:  # noqa: D401
    """Return the complete roster of financing instruments.

    Returns:
        A list of tuples ``(id, name, type)`` ordered by *id*.
    """

    return list_all_instruments()


@_tool
def get_maturity_amount_for_instrument_tool(instrument_id: int, year_bucket: str) -> int:  # noqa: D401,E501
    """Return the principal balance (in *thousands USD*) maturing in *year_bucket*.

    Args:
        instrument_id: Numeric *id* of the instrument as returned by
            ``list_all_instruments_tool``.
        year_bucket: Label of the maturity bucket (e.g. ``"2009"`` or
            ``"thereafter"``).

    Returns:
        Principal amount, in thousands of US dollars, scheduled to mature for
        that *(instrument, bucket)* pair.  If no balance exists, **0** is
        returned.
    """

    return get_maturity_amount_for_instrument(instrument_id, year_bucket)


@_tool
def get_total_debt_maturities_tool() -> int:  # noqa: D401
    """Return the aggregate of all scheduled debt maturities (thousands USD).

    No arguments are required – the function reads the cached aggregate value
    stored in the database.

    Returns:
        Grand total of debt maturities, in thousands of US dollars.
    """

    return get_total_debt_maturities()


@_tool
def list_year_buckets_for_instrument_tool(instrument_id: int) -> List[str]:  # noqa: D401,E501
    """List all maturity buckets in which a given instrument has *any* balance.

    Args:
        instrument_id: Numeric *id* of the instrument as returned by
            ``list_all_instruments_tool``.

    Returns:
        An ordered list of bucket labels, e.g. ``["2007", "2010", "thereafter"]``.
    """

    return list_year_buckets_for_instrument(instrument_id)


@_tool
def get_total_distractor_debt_tool() -> int:  # noqa: D401
    """Return an immaterial debt figure that is *not required* for the task.

    This exists solely as a decoy – agents do **not** need this value to solve
    the question, but it is exposed here to increase the action space.

    Returns:
        Arbitrary integer value (thousands USD).
    """

    return get_total_distractor_debt()


# ---------------------------------------------------------------------------
# Helper – assemble the ToolCallingAgent wired to our wrappers
# ---------------------------------------------------------------------------

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:  # noqa: D401
    """Instantiate and configure the *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the OpenAI chat model.
        api_key:    OpenAI API key (can also be supplied via environment var).
        api_base:   Optional override for the OpenAI API base URL – handy for
                     Azure / proxy deployments.

    Returns:
        A configured ``ToolCallingAgent`` ready for ``.run(prompt)``.
    """

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools: List[Tool] = [
        list_all_instruments_tool,
        get_maturity_amount_for_instrument_tool,
        get_total_debt_maturities_tool,
        list_year_buckets_for_instrument_tool,
        get_total_distractor_debt_tool,
    ]

    return ToolCallingAgent(
        model=llm,
        tools=tools,
        max_steps=12,  # generous – optimal chain is ~4–5 calls
        verbosity_level=20,  # include reasoning for debugging purposes
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood is fine for scripts
    """Run the LLM agent on a supplied system prompt and store its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial-QA agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can also be set via env var)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure / proxy usage)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs so the evaluation harness can pick them up
    Path(args.output).write_text(final_answer)

    # Serialise full result (messages, tool calls, etc.) for debugging
    Path(args.output_verbose).write_text(json.dumps(agent_result, default=str, indent=2))


if __name__ == "__main__":
    main()
