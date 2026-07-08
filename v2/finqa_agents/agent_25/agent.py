import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra provides it
    raise ImportError(
        "The 'smolagents' package must be installed in the runtime environment. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from *our* augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_backlog_amount,
    get_companywide_backlog_amount,
    # --- purely noisy helpers ----------------------------------------------
    get_contract_awards_value,
    get_employee_headcount,
    list_segments,
)

###############################################################################
#                             smolagents wrappers                             #
###############################################################################
# We wrap every helper with @tool so that the LLM can invoke it.  Docstrings   #
# include an "Args:" section because smolagents parses them to build the JSON  #
# schema that is sent to the model.                                           #
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of fiscal years for which backlog data exist."""
    return list_available_years()


@_make_tool
def get_backlog_amount_tool(segment: str, year: int, category: str) -> float:
    """Return the backlog amount (in millions USD) for *segment/year/category*.

    Args:
        segment: Name of the business segment, e.g. "Ingalls".
        year:    Fiscal year, for example ``2017``.
        category: Either ``"funded"`` or ``"unfunded"`` (case-insensitive).
    """
    return get_backlog_amount(segment, year, category)


@_make_tool
def get_companywide_backlog_amount_tool(year: int, category: str) -> float:
    """Return the *company-wide* backlog amount for a given year & category.

    Args:
        year:     Fiscal year – e.g. ``2017``.
        category: Either ``"funded"`` or ``"unfunded"``.
    """
    return get_companywide_backlog_amount(year, category)


# ------------------------- distraction helpers ------------------------------

@_make_tool
def get_contract_awards_value_tool(segment: str, year: int) -> float:
    """Return the annual *contract awards* value for a segment (noise).

    Args:
        segment: Business segment name.
        year:    Fiscal year.
    """
    return get_contract_awards_value(segment, year)


@_make_tool
def get_employee_headcount_tool(segment: str, year: int) -> int:
    """Return the employee headcount for a segment and year (noise).

    Args:
        segment: Business segment name.
        year:    Fiscal year.
    """
    return get_employee_headcount(segment, year)


@_make_tool
def list_segments_tool() -> List[str]:
    """Return an alphabetically-sorted list of all business segments (noise)."""
    return list_segments()


# A flat list of Tool objects that will be registered with the agent
TOOLS = [
    list_available_years_tool,
    get_backlog_amount_tool,
    get_companywide_backlog_amount_tool,
    # --- noise -------------------------------------------------------------
    get_contract_awards_value_tool,
    get_employee_headcount_tool,
    list_segments_tool,
]

# ---------------------------------------------------------------------------
#                     Helper: build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Return a smolagents ToolCallingAgent wired to our tool-wrappers."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=TOOLS,
        max_steps=12,          # generous, yet prevents runaway loops
        verbosity_level=10,    # capture detailed trace for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#                               CLI entry-point                               
# ---------------------------------------------------------------------------

def _json_dump(obj: Any) -> str:
    """Safely convert *obj* to JSON using ``default=str`` to avoid crashes."""
    return json.dumps(obj, indent=2, default=str)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set via env)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL override")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Write the plain answer
    final_answer: str = str(agent_result.output).strip()
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose trace – use default=str so every object becomes JSON-serialisable
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": agent_result.messages,  # can be complex objects; default=str handles them
    }
    Path(args.output_verbose).write_text(_json_dump(verbose_payload), encoding="utf-8")


if __name__ == "__main__":
    main()