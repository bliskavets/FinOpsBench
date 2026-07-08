import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (present in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n        `pip install smolagents` before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_entity,
    list_all_entities,
    get_fiscal_dates_for_range,
    fetch_cumulative_return,
    compute_difference,
    get_random_daily_close,
)

###############################################################################
# Tool wrappers – every wrapper MUST have a full docstring that documents all #
# parameters and the return value, otherwise smolagents will refuse to build  #
# the JSON schema.                                                             #
###############################################################################


@_make_tool
def resolve_entity_tool(name: str) -> int:
    """Return the *internal* identifier that corresponds to ``name``.

    Args:
        name: The entity's human-readable disclosure name (case-insensitive),
            e.g. ``"netapp inc ."`` or ``"S&P 500 information technology"``.

    Returns:
        The integer ``entity_id`` that uniquely identifies the given entity in
        the database.
    """
    return resolve_entity(name)


@_make_tool
def list_all_entities_tool(prefix: str = "") -> List[str]:
    """List every entity name stored in the dataset.

    Args:
        prefix: Optional case-insensitive prefix.  When provided, only entity
            names that *start* with this prefix are returned.  Defaults to an
            empty string (no filtering).

    Returns:
        A list of entity names sorted alphabetically.
    """
    return list_all_entities(prefix)


@_make_tool
def get_fiscal_dates_for_range_tool(start: str, end: str) -> List[str]:
    """Return fiscal-period labels that fall lexically between *start* and *end*.

    Args:
        start: The lower-bound fiscal-period label, e.g. ``"4/09"``.
        end:   The upper-bound fiscal-period label, e.g. ``"4/14"``.

    Returns:
        A list of fiscal-period labels ordered lexically (which corresponds to
        chronological ordering for the generated dataset).
    """
    return get_fiscal_dates_for_range(start, end)


@_make_tool
def fetch_cumulative_return_tool(entity_id: int, date_label: str) -> float:
    """Fetch the cumulative total return for the given *entity* and *date*.

    Args:
        entity_id: The integer identifier obtained via :pyfunc:`resolve_entity`.
        date_label: Fiscal-period label such as ``"4/14"``.

    Returns:
        The cumulative return value, expressed on a $100 base.  For example,
        ``197.58`` means +97.58 % over the baseline.
    """
    return fetch_cumulative_return(entity_id, date_label)


@_make_tool
def compute_difference_tool(a: float, b: float, decimals: int = 2) -> float:
    """Compute *a − b* and round the result.

    Args:
        a: The minuend.
        b: The subtrahend.
        decimals: Number of decimal places to round the result to.  Defaults to
            ``2``.

    Returns:
        The rounded difference ``a − b``.
    """
    return compute_difference(a, b, decimals=decimals)


@_make_tool
def get_random_daily_close_tool(entity_name: str) -> float:
    """Return a random historical closing price for *entity_name* (distractor).

    Args:
        entity_name: Human-readable entity name.

    Returns:
        A (random) closing-price value.  This tool is **not** required to solve
        the primary task; it exists merely as a red herring.
    """
    return get_random_daily_close(entity_name)


# ---------------------------------------------------------------------------
# Helper to construct the LLM-backed agent wired with the above tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent with all domain-specific tools wired in."""

    tool_list = [
        resolve_entity_tool,
        list_all_entities_tool,
        get_fiscal_dates_for_range_tool,
        fetch_cumulative_return_tool,
        compute_difference_tool,
        get_random_daily_close_tool,  # red herring
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=10,        # more than enough for this task
        verbosity_level=20,  # include tool calls and thoughts in verbose trace
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line interface entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's full trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the plain answer and the verbose trace
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()