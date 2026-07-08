import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency :  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _as_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it via\n"
        "    pip install smolagents\n" + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain specific logic – import the *augmented* tool functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_financial_items,
    resolve_item_alias,
    list_reporting_units,
    amount_millions,
    difference_millions,
    random_financial_fact,
)

# ---------------------------------------------------------------------------
#  Wrap low-level Python helpers as JSON-schema compliant smolagent tools
# ---------------------------------------------------------------------------


@_as_tool
def list_financial_items_tool() -> List[str]:
    """Return all canonical balance-sheet / income-statement item names.

    Returns:
        List[str]: Alphabetically-sorted list of canonical item names stored in
        the synthetic finance database.
    """

    return list_financial_items()


@_as_tool
def resolve_item_alias_tool(name_or_alias: str) -> str:
    """Resolve an item **alias** to its canonical name.

    Args:
        name_or_alias (str): Either an exact canonical item name **or** a
            registered alias (e.g. "Carrying Amount (Consolidated)").

    Returns:
        str: The canonical item name as stored in the database.
    """

    return resolve_item_alias(name_or_alias)


@_as_tool
def list_reporting_units_tool() -> List[str]:
    """List all reporting units present in the dataset.

    Returns:
        List[str]: Alphabetically-sorted names of reporting units (e.g.
        "Citigroup – Consolidated", "Citigroup – EMEA", …).
    """

    return list_reporting_units()


@_as_tool
def amount_millions_tool(item_name_or_alias: str, unit_name: str, fiscal_year: int) -> int:
    """Fetch an audited amount in *millions of USD*.

    Args:
        item_name_or_alias (str): Canonical item name **or** any recognised
            alias.
        unit_name (str): Exact reporting-unit name (for example,
            "Citigroup – Consolidated").
        fiscal_year (int): Fiscal year (e.g. 2008).

    Returns:
        int: Amount expressed in millions of USD.
    """

    return amount_millions(item_name_or_alias, unit_name, fiscal_year)


@_as_tool
def difference_millions_tool(later_year_value: int, earlier_year_value: int) -> int:
    """Compute a year-over-year difference.

    Args:
        later_year_value (int): Amount for the later year (e.g. 2008).
        earlier_year_value (int): Amount for the earlier year (e.g. 2007).

    Returns:
        int: Arithmetic difference ``later_year_value − earlier_year_value`` (can
        be negative).
    """

    return difference_millions(later_year_value, earlier_year_value)


@_as_tool
def random_financial_fact_tool() -> str:
    """Return a random financial fact (mostly for distraction).

    Returns:
        str: A sentence describing a randomly-selected financial fact.
    """

    return random_financial_fact()


# ---------------------------------------------------------------------------
# Helper : Build the tool-calling agent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our financial-reasoning tools.

    Args:
        model_name (str, optional): Chat-model identifier (defaults to
            ``gpt-3.5-turbo-0613``).
        api_key (str, optional): Provider API key (e.g. OpenAI key).
        api_base (str, optional): Optional non-default base URL for the API.

    Returns:
        ToolCallingAgent: Ready-to-run agent capable of structured tool calls.
    """

    tool_registry = [
        list_financial_items_tool,
        resolve_item_alias_tool,
        list_reporting_units_tool,
        amount_millions_tool,
        difference_millions_tool,
        random_financial_fact_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – wire everything together
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="Provider API key")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)  # RunResult when return_full_result=True

    final_answer: str = str(getattr(run_result, "output", run_result)).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": str(getattr(run_result, "messages", "<not available>")),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
