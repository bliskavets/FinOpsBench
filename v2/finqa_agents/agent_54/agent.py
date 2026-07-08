import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents (available in the evaluation VM)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – present in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with  pip install smolagents  before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in our environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_name,
    get_inventory_balance,
    get_lifo_adjustment_amount,
    get_valuation_method_id,
    list_supported_valuation_methods,
    search_company_names,
)

###############################################################################
#                         Wrap helpers as smolagents Tools                   #
###############################################################################
# NOTE:  The smolagents "@tool" decorator *parses* docstrings to build an
# OpenAI-compatible JSON schema.  It expects Google-style "Args:" / "Returns:"
# sections.  The earlier version used NumPy style which caused a runtime
# DocstringParsingException.  All docstrings below therefore follow the Google
# convention to remain compatible with smolagents.
###############################################################################


@_make_tool
def search_company_names_tool(keyword: str) -> List[int]:
    """Search for companies whose names contain a substring.

    Args:
        keyword: Case-insensitive substring to look for within company names.

    Returns:
        A list of integer *company_id* values whose names contain ``keyword``.
        The list is empty when nothing matches.
    """

    return search_company_names(keyword)


@_make_tool
def get_company_name_tool(company_id: int) -> str:
    """Resolve a company ID to its full legal name.

    Args:
        company_id: The primary-key identifier returned by
            ``search_company_names_tool``.

    Returns:
        The exact company name associated with ``company_id``.
    """

    return get_company_name(company_id)


@_make_tool
def get_valuation_method_id_tool(method_name: str) -> int:
    """Translate a valuation method label (e.g. "FIFO") to its internal ID.

    Args:
        method_name: The valuation method label such as "FIFO" or "LIFO".

    Returns:
        The integer *method_id* used by the database for ``method_name``.
    """

    return get_valuation_method_id(method_name)


@_make_tool
def get_inventory_balance_tool(company_id: int, year: int, method_id: int) -> int:
    """Retrieve an inventory balance.

    Args:
        company_id: Identifier for the company.
        year: Fiscal year (e.g. 2005).
        method_id: Identifier of the valuation method (as obtained from
            ``get_valuation_method_id_tool``).

    Returns:
        The inventory balance in *thousands of USD* for the specified tuple.
    """

    return get_inventory_balance(company_id, year, method_id)


# ------------------------------ Optional / Decoy ----------------------------


@_make_tool
def get_lifo_adjustment_amount_tool(company_id: int, year: int) -> Optional[int]:
    """(Decoy) Return the raw LIFO adjustment amount for a company-year pair.

    Args:
        company_id: Identifier of the company.
        year: Fiscal year.

    Returns:
        The difference (LIFO − FIFO) in thousands of USD *or* ``None`` if the
        information is unavailable.  This value is **not** the percentage asked
        for in the task – it is provided only as a potential distraction.
    """

    return get_lifo_adjustment_amount(company_id, year)


@_make_tool
def list_supported_valuation_methods_tool() -> List[str]:
    """List all valuation method names present in the database.

    Returns:
        Alphabetically sorted valuation method labels (e.g. ``["FIFO", "LIFO", ...]``).
    """

    return list_supported_valuation_methods()


###############################################################################
#                         Construct the Tool-Calling Agent                   #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a ``ToolCallingAgent`` wired to the above tools.

    Args:
        model_name: OpenAI chat-model identifier (default: ``gpt-3.5-turbo-0613``).
        api_key:  OpenAI API key (can also be supplied via environment variable).
        api_base: Optional alternate OpenAI-compatible endpoint.

    Returns:
        A fully initialised ``ToolCallingAgent`` instance.
    """

    tools = [
        search_company_names_tool,
        get_company_name_tool,
        get_valuation_method_id_tool,
        get_inventory_balance_tool,
        get_lifo_adjustment_amount_tool,  # decoy
        list_supported_valuation_methods_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=llm,
        tools=tools,
        max_steps=10,
        return_full_result=True,
    )


###############################################################################
#                               CLI wrapper                                   #
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert *smolagents* ``ChatMessage`` objects into JSON-serialisable dicts."""

    serialisable: List[Any] = []
    for m in messages:
        # Newer pydantic objects support ``model_dump``
        if hasattr(m, "model_dump"):
            serialisable.append(m.model_dump())
        else:
            try:
                serialisable.append(m.__dict__)
            except Exception:  # noqa: BLE001
                serialisable.append(str(m))
    return serialisable


def main() -> None:  # noqa: D401 – imperative CLI function
    """Run the LLM-based agent and store both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the inventory-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's **final answer**")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call transcript",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set via env)")
    parser.add_argument("--api_base", default=None, help="Optional alternative API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read the system prompt from disk
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Construct the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # ------------------------------------------------------------------
    # 3️⃣  Run the agent conversation
    # ------------------------------------------------------------------
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # ------------------------------------------------------------------
    # 4️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
