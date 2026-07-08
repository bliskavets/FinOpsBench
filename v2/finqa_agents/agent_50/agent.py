import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# smolagents (light-weight agent framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – framework is expected to exist in eval image
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our *augmented* tool set
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after smolagents check on purpose
    list_events,
    get_event_id,
    list_stock_classes,
    get_class_id,
    get_stage_shares,
    calculate_difference,
    get_region_for_class,
    list_classes_in_region,
    get_total_region_shares,
)

# ---------------------------------------------------------------------------
# We wrap every helper with the @tool decorator so the LLM can invoke it.
# Each docstring **must** list all arguments so that `smolagents` can build a
# JSON schema for the function signature.
# ---------------------------------------------------------------------------


@tool
def list_events_tool() -> list[str]:
    """Return the names of **all** corporate events stored in the database."""

    return list_events()


@tool
def get_event_id_tool(event_name: str) -> int:
    """Translate an *event name* into its numeric identifier.

    Args:
        event_name: The name of the event exactly as returned by
            `list_events_tool` (case-insensitive match is accepted).

    Returns:
        The internal integer ID for the specified event.
    """

    return get_event_id(event_name)


@tool
def list_stock_classes_tool() -> list[str]:
    """Return the textual names of every stock class present in the ledger."""

    return list_stock_classes()


@tool
def get_class_id_tool(class_name: str) -> int:
    """Translate a *class name* into its numeric identifier.

    Args:
        class_name: The stock class name exactly as returned by
            `list_stock_classes_tool` (case-insensitive).

    Returns:
        The internal integer ID for the specified stock class.
    """

    return get_class_id(class_name)


@tool
def get_stage_shares_tool(class_name: str, event_name: str, stage: str) -> int:
    """Return the number of outstanding shares for a class at an event & stage.

    Args:
        class_name: The stock class of interest (e.g. "class usa").
        event_name: The corporate event (e.g. "visa true-up 2008").
        stage: Either "pre" (before event) or "post" (after event).

    Returns:
        The number of shares (integer) corresponding to the query.
    """

    return get_stage_shares(class_name, event_name, stage)


@tool
def calculate_difference_tool(pre_shares: int, post_shares: int) -> int:
    """Compute *pre_shares − post_shares*.

    Args:
        pre_shares: Share count *before* the event.
        post_shares: Share count *after* the event.

    Returns:
        The arithmetic difference.  A positive number means the count
        decreased, a negative number means it increased.
    """

    return calculate_difference(pre_shares, post_shares)


@tool
def get_region_for_class_tool(class_name: str) -> str:
    """Return the geographic region associated with a stock class.

    Args:
        class_name: The class whose region you want to know.

    Returns:
        The region name (e.g. "north america").
    """

    return get_region_for_class(class_name)


@tool
def list_classes_in_region_tool(region: str) -> list[str]:
    """List all stock classes that belong to the supplied *region*.

    Args:
        region: Geographic region label (case-insensitive).

    Returns:
        A list of stock-class names.
    """

    return list_classes_in_region(region)


@tool
def get_total_region_shares_tool(region: str, event_name: str, stage: str) -> int:
    """Return aggregate shares for *all* classes in a region at an event & stage.

    Args:
        region: Geographic region (e.g. "europe").
        event_name: Corporate event name.
        stage: Either "pre" or "post".

    Returns:
        The sum of the shares for all matching classes.  Zero if none found.
    """

    return get_total_region_shares(region, event_name, stage)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to the tools above."""

    toolset = [
        list_events_tool,
        get_event_id_tool,
        list_stock_classes_tool,
        get_class_id_tool,
        get_stage_shares_tool,
        calculate_difference_tool,
        get_region_for_class_tool,
        list_classes_in_region_tool,
        get_total_region_shares_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,  # generous but finite budget
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and record outputs."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the full agent trace (messages & tool calls)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for OpenAI backend")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can also be set via env var)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    #    The test harness expects a plain integer in the output file.
    Path(args.output).write_text(result.output.strip())

    # Save full verbose trace for debugging / grading transparency
    trace = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()
