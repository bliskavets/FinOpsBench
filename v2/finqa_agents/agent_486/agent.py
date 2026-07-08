import argparse
import json
import sys
import subprocess
from pathlib import Path
from typing import Optional, List, Tuple

# ---------------------------------------------------------------------------
# Ensure the *augmented* synthetic DB exists so that the tools can work.
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _ensure_db_exists() -> None:
    """Create the SQLite DB (via the generator script) if it is missing."""
    if DB_PATH.exists():
        return  # nothing to do

    # Lazy import to avoid the dependency unless we actually need it
    import synthetic_db_generator_augmented as dbgen  # noqa: WPS433 (allow import inside fn)

    subprocess.run(
        [sys.executable, str(Path(dbgen.__file__).resolve()), "--output", str(DB_PATH)],
        check=True,
    )


# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment must have smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  (import after smolagents availability)
    list_companies as _list_companies,
    get_company_id_by_name as _get_company_id_by_name,
    get_beginning_balance as _get_beginning_balance,
    get_ending_balance as _get_ending_balance,
    get_allowance_movements as _get_allowance_movements,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################


@_make_tool
def list_companies() -> List[str]:
    """Return all company names currently stored in the database.

    Returns:
        List[str]: Alphabetically-sorted list of company names.
    """
    return _list_companies()


@_make_tool
def get_company_id_by_name(company_name: str) -> int:
    """Translate a company *name* to its numeric identifier.

    Args:
        company_name (str): Exact (case-insensitive) company name.

    Returns:
        int: Internal ``company_id`` corresponding to *company_name*.
    """
    cid = _get_company_id_by_name(company_name)
    if cid is None:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return cid


@_make_tool
def get_beginning_balance(company_id: int, year: int) -> int:
    """Fetch the *beginning* allowance balance (in millions of USD).

    Args:
        company_id (int): Identifier obtained from ``get_company_id_by_name``.
        year (int): Fiscal year (e.g., 2016).

    Returns:
        int: Beginning balance in millions of USD.
    """
    return _get_beginning_balance(company_id, year)


@_make_tool
def get_ending_balance(company_id: int, year: int) -> int:
    """Fetch the *ending* allowance balance (in millions of USD).

    Args:
        company_id (int): Company identifier.
        year (int): Fiscal year.

    Returns:
        int: Ending balance in millions of USD.
    """
    return _get_ending_balance(company_id, year)


@_make_tool
def get_allowance_movements(company_id: int, year: int) -> List[Tuple[str, int]]:
    """Return detailed allowance movements for a given company & year.

    Args:
        company_id (int): Company identifier.
        year (int): Fiscal year.

    Returns:
        List[Tuple[str,int]]: Sequence of ``(movement_type, amount)`` tuples.
    """
    return _get_allowance_movements(company_id, year)


###############################################################################
#                         AGENT CONSTRUCTION HELPER                           #
###############################################################################

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* wired to the finance tools.

    Args:
        model_name: Chat model name (e.g. ``gpt-3.5-turbo-0613``).
        api_key: Provider API key (optional; falls back to env var).
        api_base: Alternative base URL (optional).

    Returns:
        ToolCallingAgent: Configured agent instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=[
            list_companies,
            get_company_id_by_name,
            get_beginning_balance,
            get_ending_balance,
            get_allowance_movements,
        ],
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
#                                     CLI                                     #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood not needed
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key (optional – env var fallback)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Ensure DB exists *before* creating tools that query it
    _ensure_db_exists()

    # 2️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 3️⃣  Build and run the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    exec_result = agent.run(system_prompt)

    final_answer = str(exec_result.output).strip()

    # 4️⃣  Persist results
    Path(args.output).write_text(final_answer)

    # The exact attribute names on the returned object can vary across
    # *smolagents* versions, so we capture what we safely can.
    verbose_payload = {
        "final_answer": final_answer,
        "messages": getattr(exec_result, "messages", None),
        # Prefer `tool_calls`; fall back to `calls` or omit entirely.
        "tool_calls": getattr(exec_result, "tool_calls", getattr(exec_result, "calls", None)),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
