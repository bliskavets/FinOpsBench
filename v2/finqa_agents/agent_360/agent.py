import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party – provided inside the evaluation container
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed inside the evaluation environment.") from exc

from smolagents.tools import tool  # the decorator that turns a function into a Tool object

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_index_alias,
    get_yearly_values_for_index,
    calculate_percentage_return,
    list_all_index_names,
    get_quarterly_values,
)


# ============================  TOOL WRAPPERS  ============================= #

@tool
def resolve_index_alias_tool(alias: str) -> int:
    """Resolve a textual *alias* to the internal numeric id used in the database.

    Args:
        alias (str): Any string that might refer to a known market index
            (e.g. "Dow Jones U.S. Technology Supersector Index", "DJUSTC").

    Returns:
        int: Primary-key ``id`` from the ``indices`` table uniquely identifying
        the requested index.
    """
    return resolve_index_alias(alias)


@tool
def get_yearly_values_for_index_tool(index_id: int, start_year: int, end_year: int) -> List[float]:
    """Retrieve year-end values for *index_id* between *start_year* and *end_year*.

    Args:
        index_id (int): Internal numeric id obtained from ``resolve_index_alias``.
        start_year (int): First (earliest) fiscal year in the requested range.
        end_year (int): Last (latest) fiscal year in the requested range.

    Returns:
        List[float]: Chronologically ordered list of year-end dollar values for
        the specified index within the inclusive year range.
    """
    return get_yearly_values_for_index(index_id, start_year, end_year)


@tool
def calculate_percentage_return_tool(initial_value: float, final_value: float) -> float:
    """Calculate the percentage return between two dollar values.

    Args:
        initial_value (float): The starting value (denominator of the return calculation).
        final_value (float): The ending value (numerator of the return calculation).

    Returns:
        float: Percentage change computed as ``(final − initial) / initial * 100``.
    """
    return calculate_percentage_return(initial_value, final_value)


# ------------------------  Supplementary / noisy tools  -------------------- #

@tool
def list_all_index_names_tool() -> List[str]:
    """List every canonical index name stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of canonical index names.  This
        information may be useful for exploration but is **not** required for
        computing a 6-year return.
    """
    return list_all_index_names()


@tool
def get_quarterly_values_tool(index_id: int, year: int) -> List[Tuple[int, float]]:
    """Return quarterly values for a particular index and fiscal year.

    Args:
        index_id (int): Numeric id of the index obtained from ``resolve_index_alias``.
        year (int): Fiscal year for which quarterly data is requested.

    Returns:
        List[Tuple[int, float]]: A list of ``(quarter, value)`` tuples ordered by quarter.
        This tool is intentionally provided as a potential distraction – it is
        not required to answer the current question about 6-year *year-end* returns.
    """
    return get_quarterly_values(index_id, year)


# ============================  AGENT BUILDER  ============================== #

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to the tool wrappers defined above.

    Args:
        model_name (str): Identifier of the chat model to use (e.g. ``gpt-3.5-turbo-0613``).
        api_key (Optional[str]): API key for the LLM provider.
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance ready for ``.run(system_prompt)``.
    """

    tools = [
        resolve_index_alias_tool,
        get_yearly_values_for_index_tool,
        calculate_percentage_return_tool,
        list_all_index_names_tool,
        get_quarterly_values_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ===============================  CLI  ===================================== #

def main() -> None:
    """Entry-point: run the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    answer_text = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_text)

    verbose_payload = {
        "answer": answer_text,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
