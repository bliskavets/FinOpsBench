import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n"
        "`pip install smolagents` before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    search_companies,
    get_total_debt,
    calculate_percentage_change,
    average_total_debt_across_companies,
    list_top_debt_companies,
)

###############################################################################
# 1.  Wrap every helper with @tool so the LLM can invoke them programmatically
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of **all** companies stored in the database.

    Returns:
        A list with the company names (sorted alphabetically).
    """

    return list_companies()


@_make_tool
def search_companies_tool(substring: str) -> List[str]:
    """Find company names that contain the supplied *substring* (case-insensitive).

    Args:
        substring: A fragment of the company name to look for.  Matching is
            case-insensitive and can occur anywhere within the company name.

    Returns:
        All matching company names sorted alphabetically.  If no company
        matches, the list is empty.
    """

    return search_companies(substring)


@_make_tool
def get_total_debt_tool(company_name: str, year: int) -> Optional[float]:
    """Retrieve the *total-debt* figure (in millions USD) for a company & year.

    Args:
        company_name: The exact name of the company as returned by
            `list_companies_tool` or `search_companies_tool`.
        year: Fiscal year (e.g. 2013).

    Returns:
        The total-debt amount expressed in millions of USD, or **None** if no
        data is available for the (company, year) pair.
    """

    return get_total_debt(company_name, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: The initial numeric value.
        new_value: The new numeric value.

    Returns:
        Percentage change — positive if *new_value* is higher, negative if
        lower.
    """

    return calculate_percentage_change(old_value, new_value)


# -------------------- Optional / decoy tools --------------------------------


@_make_tool
def average_total_debt_across_companies_tool(year: int) -> Optional[float]:
    """Return mean total-debt across *all* companies for a given year.

    Args:
        year: Fiscal year (e.g. 2014).

    Returns:
        The average total debt (millions USD) or **None** if the year is not
        present in the database.
    """

    return average_total_debt_across_companies(year)


@_make_tool
def list_top_debt_companies_tool(year: int, top_n: int = 3) -> List[Tuple[str, float]]:
    """List the top-N companies ranked by total debt for *year*.

    Args:
        year: Fiscal year to inspect.
        top_n: How many companies to return (default = 3).

    Returns:
        A list of `(company_name, total_debt_millions)` tuples sorted by debt
        descending.
    """

    return list_top_debt_companies(year, top_n)


###############################################################################
# 2.  Build the Tool-Calling Agent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* `ToolCallingAgent` wired to tools."""

    tool_bundle = [
        list_companies_tool,
        search_companies_tool,
        get_total_debt_tool,
        calculate_percentage_change_tool,
        average_total_debt_across_companies_tool,  # decoy
        list_top_debt_companies_tool,              # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_bundle,
        model=model,
        max_steps=10,
        verbosity_level=20,  # keeps reasoning trace for verbose output
        return_full_result=True,
    )

###############################################################################
# 3.  CLI entry-point
###############################################################################

def _serialise_messages(raw_messages: List[Any]) -> List[str]:
    """Convert chat-message objects to str so that `json.dumps` succeeds."""

    return [str(m) for m in raw_messages]


def main() -> None:  # noqa: D401 – imperative CLI function
    """Run the LLM agent on the provided system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Execute the tool-calling finance agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the full reasoning & tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model identifier.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional).")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text("utf-8")

    # 2️⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist artefacts for the evaluation harness
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise_messages(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
