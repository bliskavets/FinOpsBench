import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation environment must supply it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from our *augmented* toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_year_id,
    get_average_spot_rate_by_year_id,
    calculate_percentage_change,
    get_hydrology_index,  # distraction – not required for the optimal chain
)

###############################################################################
#  Tool wrappers – every function is decorated so the LLM can call it.        #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all calendar years present in the database.

    Returns:
        List[int]: Sorted list of calendar years for which *any* information
            exists in the synthetic database.
    """

    return list_available_years()


@_make_tool
def get_year_id_tool(note_contains: str) -> Optional[int]:
    """Locate the internal *year_id* whose note contains a substring.

    Args:
        note_contains (str): Substring to look for inside the **note** field
            of the *years* table (for example, "2015").

    Returns:
        Optional[int]: The matching *year_id*, or ``None`` if no match exists.
    """

    return get_year_id(note_contains)


@_make_tool
def get_average_spot_rate_by_year_id_tool(year_id: int) -> Optional[float]:
    """Fetch the average spot rate for a given *year_id*.

    Args:
        year_id (int): Internal identifier of the calendar year whose average
            spot rate (in R$/MWh) is requested.

    Returns:
        Optional[float]: Average spot rate, or ``None`` if the data is missing.
    """

    return get_average_spot_rate_by_year_id(year_id)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> str:
    """Compute the rounded percentage change from *start_value* to *end_value*.

    Args:
        start_value (float): Initial value (denominator of the percentage-change
            calculation).
        end_value (float): Final value (numerator of the percentage-change
            calculation).

    Returns:
        str: Percentage change rounded to the nearest integer and suffixed with
            the percent sign (e.g., "-67%", "12%").
    """

    return calculate_percentage_change(start_value, end_value)


@_make_tool
def get_hydrology_index_tool(year: int, subsystem: str) -> Optional[float]:
    """Return a (fictitious) hydrology index for a given year and subsystem.

    Args:
        year (int): Calendar year of interest.
        subsystem (str): Brazilian grid subsystem (e.g., "South").

    Returns:
        Optional[float]: Hydrology index between ~0.4 and 1.6, or ``None`` if
            the record is absent.  This information is *not* needed to answer
            the current question and mainly acts as a distractor.
    """

    return get_hydrology_index(year, subsystem)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent wired with our tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent instance."""

    tool_registry = [
        list_available_years_tool,
        get_year_id_tool,
        get_average_spot_rate_by_year_id_tool,
        calculate_percentage_change_tool,
        get_hydrology_index_tool,  # distraction tool
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        verbosity_level=0,  # change to >0 for local debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ---------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract final answer & verbose trace ---------------------------------
    try:
        verbose_payload = result.model_dump(mode="json")  # pydantic v2 style
    except AttributeError:
        try:
            verbose_payload = result.json(indent=2)  # pydantic v1 fallback
        except Exception:
            verbose_payload = json.dumps({"output": str(result)}, indent=2)

    final_answer: str = getattr(result, "output", str(result)).strip()

    # 4️⃣  Persist outputs ------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, indent=2) if not isinstance(verbose_payload, str) else verbose_payload
    )


if __name__ == "__main__":
    main()
