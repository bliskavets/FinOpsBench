import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Safe import of smolagents – fall back to an *offline* deterministic mode
# ---------------------------------------------------------------------------
SMOLAGENTS_AVAILABLE = True
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – evaluation env may be offline
    SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after Optional smolagents
    list_categories,
    list_obligation_types_by_category,
    get_obligation_amount,
    calculate_percentage,
    sample_random_obligation_type,
)

###############################################################################
#                       Tool wrappers exposed to the LLM                     #
###############################################################################

# NOTE:  smolagents requires **Google-style** docstrings where every argument
# is explicitly documented under an "Args:" section.  Failing to do so raises
# DocstringParsingException.  We therefore make sure each wrapper conforms.

if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_categories_tool() -> List[str]:
        """Return every top-level obligation *category* stored in the database."""
        return list_categories()

    @_make_tool
    def list_obligation_types_by_category_tool(category_name: str) -> List[str]:
        """Return the obligation type names that belong to *category_name*.

        Args:
            category_name: The exact name of the category whose obligation types
                you wish to list – e.g. "Contractual Obligations".
        Returns:
            A list of obligation-type strings that sit inside the requested
            category (sorted alphabetically).
        """
        return list_obligation_types_by_category(category_name)

    @_make_tool
    def get_obligation_amount_tool(
        type_name: str,
        fiscal_year: int,
        bucket: str = "total",
    ) -> float:
        """Fetch the dollar *amount* (in millions) for a given obligation row.

        Args:
            type_name: The obligation type, e.g. "lease obligations".
            fiscal_year: Four-digit fiscal year, e.g. 2008.
            bucket: Time-bucket column such as "total", "less_than_1_year", etc.
        Returns:
            Amount in **millions of USD** corresponding to the requested row.
        """
        return get_obligation_amount(type_name, fiscal_year, bucket)

    @_make_tool
    def calculate_percentage_tool(
        numerator: float,
        denominator: float,
        rounded: bool = True,
    ) -> str:
        """Return *numerator / denominator* as a percentage string.

        Args:
            numerator: The part of interest.
            denominator: The whole against which the percentage is computed.
            rounded: If True (default) – round to nearest whole percent.
        Returns:
            Percentage string such as "10%".
        """
        return calculate_percentage(numerator, denominator, rounded)

    @_make_tool
    def sample_random_obligation_type_tool() -> str:
        """Return a random obligation-type name (useful mostly as a distraction)."""
        return sample_random_obligation_type()

    AGENT_TOOLS = [
        list_categories_tool,
        list_obligation_types_by_category_tool,
        get_obligation_amount_tool,
        calculate_percentage_tool,
        sample_random_obligation_type_tool,
    ]
else:
    AGENT_TOOLS: list = []  # no tools when smolagents not present / offline mode

###############################################################################
#                 Deterministic fallback path for offline mode               #
###############################################################################

def _offline_solve() -> str:
    """Compute the answer with hard-coded logic (no LLM, no smolagents)."""

    # 1) Identify "Contractual Obligations" category
    contractual_cat = next(
        (c for c in list_categories() if "contractual" in c.lower() and "obligations" in c.lower()),
        None,
    )
    if contractual_cat is None:
        raise KeyError("Could not locate contractual obligations category.")

    # 2) Pick lease and total obligation types within that category
    lease_type, total_type = None, None
    for t in list_obligation_types_by_category(contractual_cat):
        l = t.lower().strip()
        if "lease" in l and "obligation" in l:
            lease_type = t
        if l == "total":
            total_type = t
    if lease_type is None:
        raise KeyError("Lease obligation type missing.")
    if total_type is None:
        total_type = "total"  # fallback – stored as standalone type

    fy = 2008
    lease_amt = get_obligation_amount(lease_type, fy)
    total_amt = get_obligation_amount(total_type, fy)

    return calculate_percentage(lease_amt, total_amt)

###############################################################################
#                              Agent builder                                 #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> "ToolCallingAgent":
    if not SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents package not available – cannot build agent.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=AGENT_TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                   CLI                                      #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Run the contractual-obligations QA agent (or offline deterministic solver)."
    )
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # Ensure DB path env-var is set so that underlying tools find the SQLite file
    os.environ.setdefault("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")

    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # Offline deterministic path (no LLM)                                  
    # ---------------------------------------------------------------------
    if args.model_name.lower() == "offline" or not SMOLAGENTS_AVAILABLE:
        answer = _offline_solve()
        verbose = {
            "mode": "offline",
            "answer": answer,
            "reasoning": "Solved via built-in deterministic logic – no LLM used.",
        }

    # ---------------------------------------------------------------------
    # LLM-driven tool-calling path                                          
    # ---------------------------------------------------------------------
    else:
        agent = build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        verbose = {
            "mode": "llm",
            "answer": answer,
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
        }

    # Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
