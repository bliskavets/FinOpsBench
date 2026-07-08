import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment will have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    get_segment_id,
    get_effective_tax_rate,
    list_jurisdictions_for_year,
    get_statutory_tax_rate,
    get_global_statutory_tax_rate,
    list_tax_adjustments,
    get_effective_tax_rate_overall,
)

###############################################################################
#                              Tool wrappers                                  #
###############################################################################
# NOTE: smolagents derives the JSON schema for each tool automatically from
#       the signature *and* the docstring.  Therefore every parameter that
#       appears in the signature **must** be documented in an "Args:" section
#       of the docstring.  The wrappers below satisfy that requirement and
#       add no additional logic beyond delegating to the underlying function.
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all operating-segment names that have effective-tax-rate data."""

    return list_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a segment name into its internal numeric identifier.

    Args:
        segment_name: Human-readable segment name (e.g. "international").

    Returns:
        The `segment_id` integer used inside the database.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_effective_tax_rate_tool(year: int, segment_name: str) -> float:
    """Fetch the effective tax rate for a given fiscal year and operating segment.

    Args:
        year:          Fiscal year (e.g. 2017).
        segment_name:  Segment name (e.g. "international").

    Returns:
        Effective tax rate as a float percentage (e.g. 36.5).
    """

    return get_effective_tax_rate(year, segment_name)


@_make_tool
def list_jurisdictions_for_year_tool(year: int) -> List[str]:
    """List jurisdictions that have statutory-tax-rate data for the year.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of jurisdiction names.
    """

    return list_jurisdictions_for_year(year)


@_make_tool
def get_statutory_tax_rate_tool(year: int, jurisdiction: str) -> float:
    """Retrieve the statutory tax rate for a specific jurisdiction & year.

    Args:
        year:         Fiscal year (e.g. 2017).
        jurisdiction: Jurisdiction name (e.g. "global").

    Returns:
        Statutory tax rate as a float percentage (e.g. 19.3).
    """

    return get_statutory_tax_rate(year, jurisdiction)


@_make_tool
def get_global_statutory_tax_rate_tool(year: int) -> float:
    """Return the statutory tax rate recorded for jurisdiction "global".

    Args:
        year: Fiscal year (e.g. 2017).

    Returns:
        Global statutory tax rate as a float percentage.
    """

    return get_global_statutory_tax_rate(year)

# --------------------------- supplementary / noise --------------------------


@_make_tool
def list_tax_adjustments_tool(year: int) -> List[Tuple[str, float]]:
    """Return descriptions & values of one-off tax adjustments for the year.

    Args:
        year: Fiscal year.

    Returns:
        List of tuples (description, adjustment value).
    """

    return list_tax_adjustments(year)


@_make_tool
def get_effective_tax_rate_overall_tool(year: int) -> Optional[float]:
    """Return company-wide overall effective tax rate for the year, if any.

    Args:
        year: Fiscal year.

    Returns:
        Overall effective tax rate (float) or None.
    """

    return get_effective_tax_rate_overall(year)

###############################################################################
#                                 Agent                                       #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and configure the smolagents ToolCallingAgent.

    Args:
        model_name: OpenAI-compatible chat-model name.
        api_key:    API key for the model provider.
        api_base:   Optional alternative base URL.

    Returns:
        A `ToolCallingAgent` instance wired to the finance-tax tools.
    """

    tools = [
        list_segments_tool,
        get_segment_id_tool,
        get_effective_tax_rate_tool,
        list_jurisdictions_for_year_tool,
        get_statutory_tax_rate_tool,
        get_global_statutory_tax_rate_tool,
        # Noise / distraction tools
        list_tax_adjustments_tool,
        get_effective_tax_rate_overall_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
#                                   CLI                                       #
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Dict[str, str]]:
    """Convert a list of ChatMessage-like objects into JSON-serialisable dicts."""

    serialised = []
    for m in messages:
        # Best-effort: if the object exposes `role` and `content`, use them.
        role = getattr(m, "role", "unknown")
        content = getattr(m, "content", str(m))
        serialised.append({"role": role, "content": content})
    return serialised


def main() -> None:
    """Run the agent on the system prompt and store both answer & trace."""

    parser = argparse.ArgumentParser(description="Execute the finance-tax QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Write plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Prepare a JSON-serialisable verbose payload
    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": _serialise_messages(run_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()