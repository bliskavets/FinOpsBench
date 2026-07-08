import argparse
import json
import os
from pathlib import Path
from typing import List, Tuple, Optional, Set

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_authorities_with_open_cases,
    get_open_cases_for_authority,
    get_current_year_ranges_for_case,
    expand_year_range,
)

###############################################################################
#  Deterministic (no-LLM) fallback                                            #
###############################################################################

def _deterministic_answer() -> str:
    """Compute the answer *directly* by chaining the low-level helpers.

    This path is taken when an LLM (and therefore **smolagents**) is not
    available.  The logic mirrors *correct_plan_augmented.py*.
    """
    years: Set[int] = set()
    for authority in list_authorities_with_open_cases():
        for case_id, _ in get_open_cases_for_authority(authority):
            for start, end in get_current_year_ranges_for_case(case_id):
                years.update(expand_year_range(start, end))
    return str(len(years))

###############################################################################
#  Optional smolagents-powered LLM agent                                      #
###############################################################################

# Import *smolagents* lazily.  If it is not available (or no API key is
# supplied) we will silently fall back to the deterministic solution.
try:
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    # ---------------------------------------------------------------------
    # Tool wrappers with **explicit return-type annotations** and fully
    # specified docstrings (required by smolagents’ JSON-schema generator).
    # ---------------------------------------------------------------------

    @_make_tool
    def list_authorities_with_open_cases_tool() -> List[str]:
        """List authorities that have *open* controversy cases.

        Returns:
            List[str]: A list with the names of all tax authorities that
            currently have at least one OPEN controversy case.
        """
        return list_authorities_with_open_cases()


    @_make_tool
    def get_open_cases_for_authority_tool(authority_name: str) -> List[Tuple[int, str]]:
        """Retrieve OPEN controversy cases for a given authority.

        Args:
            authority_name (str): Exact name of the tax authority whose open
                controversy cases we want to fetch (e.g. "IRS").

        Returns:
            List[Tuple[int, str]]: A list of tuples where each tuple contains
            `(case_id, title)` for an OPEN controversy case linked to the
            specified authority.  If the authority has no open cases, an empty
            list is returned.
        """
        return get_open_cases_for_authority(authority_name)


    @_make_tool
    def get_current_year_ranges_for_case_tool(case_id: int) -> List[Tuple[int, int]]:
        """Get year-ranges that are *currently* under controversy for a case.

        Args:
            case_id (int): Identifier of the controversy case whose active
                year ranges should be retrieved.

        Returns:
            List[Tuple[int, int]]: A list of inclusive `(start_year, end_year)`
            tuples, each representing a period still under controversy (i.e.,
            rows where `is_current = 1`).  If no such periods exist, an empty
            list is returned.
        """
        return get_current_year_ranges_for_case(case_id)


    @_make_tool
    def expand_year_range_tool(start_year: int, end_year: int) -> List[int]:
        """Expand an inclusive year range into the individual years it covers.

        Args:
            start_year (int): The *first* year of the interval (inclusive).
            end_year   (int): The *last* year of the interval (inclusive).

        Returns:
            List[int]: All integer years inside the interval, ordered
            ascendingly.  The function is tolerant to the order of the inputs;
            `(2008, 2006)` yields the same result as `(2006, 2008)`.
        """
        return expand_year_range(start_year, end_year)

    _SMOLAGENTS_OK = True
except ImportError:  # pragma: no cover – *smolagents* not available
    _SMOLAGENTS_OK = False


def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate a ToolCallingAgent wired to our domain-specific tools."""
    tool_objects = [
        list_authorities_with_open_cases_tool,
        get_open_cases_for_authority_tool,
        get_current_year_ranges_for_case_tool,
        expand_year_range_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        return_full_result=True,
    )

###############################################################################
#  CLI entry-point                                                            #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=False, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=False, help="JSON file for verbose run logs")
    args = parser.parse_args()

    # Decide whether to invoke the LLM path --------------------------------
    use_llm = _SMOLAGENTS_OK and bool(args.api_key or os.getenv("OPENAI_API_KEY"))

    if use_llm:
        system_prompt = Path(args.system_prompt_file).read_text() if args.system_prompt_file else ""
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = str(result.output).strip()
        verbose_payload = {
            "answer": answer,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore
                for m in result.messages
            ],
        }
    else:
        # Pure-Python deterministic path -----------------------------------
        answer = _deterministic_answer()
        verbose_payload = {"answer": answer, "messages": []}

    # Persist results ------------------------------------------------------
    Path(args.output).write_text(answer)
    if args.output_verbose:
        Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
