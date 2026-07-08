import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – installed in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_lines_of_business,
    get_premium_amount,
    sum_yearly_premiums,
    get_direct_premiums,
    get_net_premiums,
    describe_metric,
    fetch_noise_note,
)

###############################################################################
# 1️⃣  Wrap the low-level helpers in smolagents-compatible @tool decorated
#     functions.  The docstring must include an "Args" section – smolagents
#     uses it to auto-generate a JSON schema.
###############################################################################

@_tool
def list_available_years_tool() -> List[int]:
    """Return the fiscal years for which re-insurance data exist.

    Returns:
        A list of fiscal years, e.g. ``[2011, 2010, 2009, ...]``.
    """
    return list_available_years()


@_tool
def list_lines_of_business_tool(year: int, premium_type: str) -> List[str]:
    """List all lines of business for a given (year, premium_type).

    Args:
        year: Fiscal year of interest (e.g. ``2010``).
        premium_type: Either ``"ceded"`` or ``"assumed"`` (case-insensitive).

    Returns:
        A list of line-of-business names, sorted alphabetically.
    """
    return list_lines_of_business(year, premium_type)


@_tool
def get_premium_amount_tool(year: int, line_of_business: str, premium_type: str) -> int:
    """Fetch the premium amount for a single line of business.

    Args:
        year: Fiscal year (e.g. ``2010``).
        line_of_business: Line of business name (e.g. ``"Property"``).
        premium_type: Either ``"ceded"`` or ``"assumed"``.

    Returns:
        Premium amount (integer dollars).
    """
    return get_premium_amount(year, line_of_business, premium_type)


@_tool
def sum_yearly_premiums_tool(year: int, premium_type: str) -> int:
    """Return the *total* premiums for a year / premium_type combination.

    Args:
        year: Fiscal year.
        premium_type: ``"ceded"`` or ``"assumed"``.

    Returns:
        Total premium amount (integer dollars).
    """
    return sum_yearly_premiums(year, premium_type)


# ---------------------------------------------------------------------------
# Supplemental / distraction tools — not necessary for the optimal solution
# ---------------------------------------------------------------------------

@_tool
def get_direct_premiums_tool(year: int) -> int:
    """Return direct premiums written in the given year.

    Args:
        year: Fiscal year.
    Returns:
        Direct premium amount.
    """
    return get_direct_premiums(year)


@_tool
def get_net_premiums_tool(year: int) -> int:
    """Return net premiums retained in the given year.

    Args:
        year: Fiscal year.
    Returns:
        Net premium amount.
    """
    return get_net_premiums(year)


@_tool
def describe_metric_tool(metric: str) -> str:
    """Provide a plain-English explanation of a metric name.

    Args:
        metric: One of ``"ceded"``, ``"assumed"``, ``"direct"``, or ``"net"``.
    Returns:
        Human-readable description.
    """
    return describe_metric(metric)


@_tool
def fetch_noise_note_tool(note_id: int) -> str:
    """Fetch a row from the purposely irrelevant *noise_unrelated* table.

    Args:
        note_id: Primary-key ID (1-3 exist).
    Returns:
        The textual note content.
    """
    return fetch_noise_note(note_id)

###############################################################################
# 2️⃣  Helper to instantiate the ToolCallingAgent wired to the above tools
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Build and return a configured ``ToolCallingAgent`` instance.

    Args:
        model_name: Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the provider.
        api_base: Optional custom base URL.
    """

    toolset = [
        list_available_years_tool,
        list_lines_of_business_tool,
        get_premium_amount_tool,
        sum_yearly_premiums_tool,
        # Decoy tools
        get_direct_premiums_tool,
        get_net_premiums_tool,
        describe_metric_tool,
        fetch_noise_note_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=20,   # capture intermediate reasoning for debugging
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point – execute the agent & persist its outputs
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose reasoning logs")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Read the system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2. Build & run the agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result: Any = agent.run(system_prompt)

    # ``run_result`` can be either:
    #   • a plain primitive (str/int) if ``return_full_result=False`` OR
    #   • a ToolAgentResult with .output / .messages attrs when
    #     ``return_full_result=True`` (which we enabled).

    if hasattr(run_result, "output"):
        final_answer = str(run_result.output)
        verbose_messages = [
            m.dict() if hasattr(m, "dict") else str(m) for m in getattr(run_result, "messages", [])
        ]
    else:
        final_answer = str(run_result)
        verbose_messages = []

    # ---------------------------------------------------------------------
    # 3. Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer.strip(), encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": verbose_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()