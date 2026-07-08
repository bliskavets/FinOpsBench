import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the harness guarantees install
    raise ImportError(
        "The smolagents package is required to run agent.py. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    list_company_fiscal_years,
    get_shareholder_return,
    get_first_and_last_years,
    # distraction tools
    get_dividend,
    list_stock_indices,
    get_index_return,
)

###############################################################################
# 1️⃣  Wrap low-level helpers with @tool so the LLM can invoke them            #
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal integer identifier for a company.

    Args:
        company_name: The (case-insensitive) name of the company, e.g. "Apple Inc.".

    Returns:
        The numeric company_id used inside the database, or ``None`` if the
        company cannot be found.
    """
    return get_company_id(company_name)


@_make_tool
def list_company_fiscal_years_tool(company_id: int) -> List[int]:
    """List all fiscal years available for a company.

    Args:
        company_id: The numeric identifier obtained via ``get_company_id_tool``.

    Returns:
        An **ascending** list of fiscal-year integers for which shareholder-
        return data exists.
    """
    return list_company_fiscal_years(company_id)


@_make_tool
def get_shareholder_return_tool(company_id: int, fiscal_year: int) -> int:
    """Fetch the cumulative shareholder-return value for a company-year pair.

    Args:
        company_id: Numeric identifier of the company.
        fiscal_year: Four-digit fiscal year (e.g. 2013).

    Returns:
        The cumulative total shareholder return value expressed in the same
        units as stored in the database (dollar value of the hypothetical
        $100 investment at inception).
    """
    return get_shareholder_return(company_id, fiscal_year)


@_make_tool
def get_first_and_last_years_tool(company_id: int) -> Tuple[int, int]:
    """Return the earliest and latest fiscal years for which data exists.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        A tuple ``(first_year, last_year)`` corresponding to the minimum and
        maximum fiscal years recorded for the supplied company.
    """
    return get_first_and_last_years(company_id)

# ---------------------------------------------------------------------------
# Distraction / non-essential tools (exported to make environment harder)    #
# ---------------------------------------------------------------------------


@_make_tool
def get_dividend_tool(company_name: str, fiscal_year: int) -> float:
    """Return the cash dividend per share (distractor).

    Args:
        company_name: Name of the company (case-insensitive).
        fiscal_year: Target fiscal year.

    Returns:
        Dividend per share expressed in USD.
    """
    return get_dividend(company_name, fiscal_year)


@_make_tool
def list_stock_indices_tool() -> List[str]:
    """Return the names of all stock indices in the database (distractor)."""
    return list_stock_indices()


@_make_tool
def get_index_return_tool(index_name: str, fiscal_year: int) -> int:
    """Return the shareholder-return value for a stock index in a given year.

    Args:
        index_name: Name of the stock index (case-insensitive).
        fiscal_year: Four-digit fiscal year.

    Returns:
        The cumulative shareholder-return value for the index-year pair.
    """
    return get_index_return(index_name, fiscal_year)

###############################################################################
# 2️⃣  Factory function that builds a ToolCallingAgent                       #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a **smolagents** ToolCallingAgent.

    Args:
        model_name: The chat-model identifier (defaults to an OpenAI model).
        api_key: The API key to be passed to the underlying model wrapper.
        api_base: Optional alternate API base URL for self-hosted deployments.

    Returns:
        An initialised ``ToolCallingAgent`` ready to run with ``agent.run()``.
    """

    tools = [
        # Core tools needed for the optimal reasoning path
        get_company_id_tool,
        list_company_fiscal_years_tool,
        get_shareholder_return_tool,
        get_first_and_last_years_tool,
        # Distraction tools to increase search space
        get_dividend_tool,
        list_stock_indices_tool,
        get_index_return_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Helper for JSON-serialising smolagents ChatMessage objects             #
###############################################################################

def _serialise_messages(msgs: List[Any]) -> List[Any]:
    """Convert a list of ChatMessages (or other objects) into JSON-safe data."""
    serialised = []
    for m in msgs:
        if hasattr(m, "model_dump"):
            serialised.append(m.model_dump())  # Pydantic v2
        elif hasattr(m, "dict"):
            serialised.append(m.dict())        # Pydantic v1
        elif hasattr(m, "__dict__"):
            cleaned = {}
            for k, v in m.__dict__.items():
                try:
                    json.dumps(v)
                    cleaned[k] = v
                except TypeError:
                    cleaned[k] = str(v)
            serialised.append(cleaned)
        else:
            serialised.append(str(m))
    return serialised

###############################################################################
# 4️⃣  CLI entry-point                                                       #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood preferred for scripts
    """Run the LLM agent and persist both the answer and a verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the Apple-return QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required).")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the model provider.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt from disk
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
