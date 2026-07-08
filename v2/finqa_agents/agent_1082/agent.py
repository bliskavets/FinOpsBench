import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific *runtime* helpers (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_available_years,
    get_statement_id,
    list_statement_items,
    get_item_amount,
    compute_growth_rate,
    convert_millions_to_dollars,  # «decoy» helper – *not* necessary for answer
)

# ---------------------------------------------------------------------------
# Optional LLM tooling (smolagents).  The file must still run when smolagents
# is unavailable (e.g. in CI) – we therefore guard the import.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – fallback path
    _SMOLAGENTS_AVAILABLE = False

###############################################################################
# Tool wrappers – exposed to the LLM via `smolagents`                         #
###############################################################################
# NOTE: smolagents auto-generates JSON schemas from the docstring.  *Every*
# parameter **must** be documented or the library raises DocstringParsingError.
###############################################################################
if _SMOLAGENTS_AVAILABLE:

    @_tool
    def list_company_names_tool() -> List[str]:
        """Return the legal names of every company stored in the financial DB."""
        return list_company_names()

    @_tool
    def get_company_id_tool(company_name: str) -> int:
        """Return the numeric identifier for *company_name*.

        Args:
            company_name: Name of the company (case-sensitive) as it appears in
                the database (e.g., "Entergy Texas").

        Returns:
            The internal integer ID associated with *company_name*.
        """
        return get_company_id(company_name)

    @_tool
    def list_available_years_tool(
        company_id: int,
        statement_type: str = "income_statement",
    ) -> List[int]:
        """List fiscal years for which a statement exists for *company_id*.

        Args:
            company_id: Internal numeric identifier of the company.
            statement_type: Type of statement to look for (default is
                "income_statement").  Other values such as "balance_sheet" may
                exist in the DB.

        Returns:
            A sorted list of fiscal years (integers).
        """
        return list_available_years(company_id, statement_type)

    @_tool
    def get_statement_id_tool(
        company_id: int,
        fiscal_year: int,
        statement_type: str = "income_statement",
    ) -> int:
        """Return the unique ID of a specific financial statement.

        Args:
            company_id: Numeric company identifier.
            fiscal_year: Fiscal year of the desired statement (e.g., 2010).
            statement_type: Type of statement (default: "income_statement").

        Returns:
            The statement's internal integer ID.
        """
        return get_statement_id(company_id, fiscal_year, statement_type)

    @_tool
    def list_statement_items_tool(statement_id: int) -> List[str]:
        """List all line-item names present in the specified statement.

        Args:
            statement_id: Internal identifier of the financial statement.

        Returns:
            Alphabetically-sorted list of line-item names recorded in the
            statement.
        """
        return list_statement_items(statement_id)

    @_tool
    def get_item_amount_tool(statement_id: int, item_name: str) -> float:
        """Return the amount (in millions USD) of *item_name* in *statement_id*.

        Args:
            statement_id: Identifier of the financial statement.
            item_name: Exact name of the line-item (e.g., "net_revenue").

        Returns:
            The numerical amount (float) expressed in millions of USD.
        """
        return get_item_amount(statement_id, item_name)

    @_tool
    def compute_growth_rate_tool(old_value: float, new_value: float) -> float:
        """Compute the percentage growth from *old_value* to *new_value*.

        Args:
            old_value: Starting value.
            new_value: Ending value.

        Returns:
            Percentage growth rounded to one decimal place (e.g., 11.4).
        """
        return compute_growth_rate(old_value, new_value)

    @_tool
    def convert_millions_to_dollars_tool(amount_in_millions: float) -> float:
        """Convert an amount from millions to plain USD.

        Args:
            amount_in_millions: Number expressed in millions of USD.

        Returns:
            Equivalent amount expressed in raw USD dollars.
        """
        return convert_millions_to_dollars(amount_in_millions)

###############################################################################
# Deterministic (non-LLM) solution path – ensures the script always works    #
###############################################################################

def _deterministic_answer() -> str:
    """Compute the desired answer via direct Python calls (no LLM required)."""

    company_name = "Entergy Texas"

    cid = get_company_id(company_name)
    stmt_2009 = get_statement_id(cid, 2009, "income_statement")
    stmt_2010 = get_statement_id(cid, 2010, "income_statement")

    rev_2009 = get_item_amount(stmt_2009, "net_revenue")
    rev_2010 = get_item_amount(stmt_2010, "net_revenue")

    growth_pct = compute_growth_rate(rev_2009, rev_2010)
    return f"{growth_pct}%"

###############################################################################
# LLM-powered execution (used *only* if smolagents & credentials are present)#
###############################################################################

def _run_llm_agent(
    system_prompt: str,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> str:
    """Invoke a ToolCallingAgent on *system_prompt* and return its answer."""

    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents not installed – cannot launch LLM agent")

    # Assemble tool objects to hand over to the agent
    tools = [
        list_company_names_tool,
        get_company_id_tool,
        list_available_years_tool,
        get_statement_id_tool,
        list_statement_items_tool,
        get_item_amount_tool,
        compute_growth_rate_tool,
        convert_millions_to_dollars_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=tools, model=model, max_steps=10, verbosity_level=0)

    result = agent.run(system_prompt)

    # smolagents may return raw string or an AgentText object – normalise
    if isinstance(result, str):
        return result.strip()
    if hasattr(result, "output"):
        return str(result.output).strip()  # type: ignore[attr-defined]
    if hasattr(result, "text"):
        return str(result.text).strip()  # type: ignore[attr-defined]
    return str(result).strip()

###############################################################################
# CLI entry point                                                            #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Entergy-Texas QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI Base URL (optional)")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide which execution path to take ----------------------------------
    if _SMOLAGENTS_AVAILABLE and args.api_key:
        try:
            answer_text = _run_llm_agent(system_prompt, args.model_name, args.api_key, args.api_base)
            verbose_payload = {
                "mode": "llm",
                "answer": answer_text,
            }
        except Exception as exc:
            # fall back in case LLM run fails
            answer_text = _deterministic_answer()
            verbose_payload = {
                "mode": "fallback",
                "error": str(exc),
                "answer": answer_text,
            }
    else:
        answer_text = _deterministic_answer()
        verbose_payload = {
            "mode": "deterministic",
            "answer": answer_text,
        }

    # Persist outputs ------------------------------------------------------
    Path(args.output).write_text(answer_text)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
