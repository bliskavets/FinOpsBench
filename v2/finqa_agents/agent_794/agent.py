"""agent.py

A minimal *smolagents* Tool-Calling agent wired to the augmented toolset for
Advance Auto Parts, Inc.  The agent is able to call a handful of domain tools
(plus a couple of purposeful decoys) in order to answer the question that will
be supplied via a system-prompt.

The previous version of this file failed because the docstrings attached to the
wrapped functions did **not** provide per-argument descriptions.  The
`smolagents` JSON-schema generator requires every parameter mentioned in the
signature to be documented inside an "Args:" section.  This version fixes that
issue for *all* wrapped tools.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Import domain tool functions (real ones + a couple of decoys)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_fiscal_years,
    get_fiscal_period_id,
    fetch_allowance_balance,
    calculate_percentage_change,
    # –– decoys ––
    fetch_inventory_balance,
    fetch_allowance_movements,
)

###############################################################################
# Wrap every helper inside a smolagents-compatible Tool object
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies present in the database."""

    return list_companies()


@_make_tool
def list_fiscal_years_tool(company_name: str) -> List[int]:
    """List the fiscal years available for *company_name*.

    Args:
        company_name: Exact (case-insensitive) company name as stored in the DB.

    Returns:
        An ordered list of fiscal years (integers).
    """

    return list_fiscal_years(company_name)


@_make_tool
def get_fiscal_period_id_tool(company_name: str, fiscal_year: int) -> int:
    """Translate *(company_name, fiscal_year)* to the internal numeric id.

    Args:
        company_name: Exact company name.
        fiscal_year:  Fiscal year of interest (e.g. 2015).

    Returns:
        Integer primary-key id representing that fiscal period inside the DB.
    """

    return get_fiscal_period_id(company_name, fiscal_year)


@_make_tool
def fetch_allowance_balance_tool(fiscal_period_id: int, stage: str) -> int:
    """Return the allowance balance for the given period and *stage*.

    Args:
        fiscal_period_id: Primary-key id obtained from `get_fiscal_period_id`.
        stage: Either "begin" or "end" (case-insensitive).

    Returns:
        Allowance balance in *thousands* of USD.
    """

    return fetch_allowance_balance(fiscal_period_id, stage)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Starting value.
        new_value: Ending value.

    Returns:
        Percentage change rounded to one decimal place.
    """

    return calculate_percentage_change(old_value, new_value)

# ---------------------------------------------------------------------------
#  Decoy / distraction tools – not required for the optimal path
# ---------------------------------------------------------------------------

@_make_tool
def fetch_inventory_balance_tool(fiscal_period_id: int, stage: str) -> int:
    """Fetch an inventory-reserve balance (decoy).

    Args:
        fiscal_period_id: Primary-key id for the fiscal period.
        stage: "begin" or "end".

    Returns:
        Inventory reserve balance in thousands of USD.
    """

    return fetch_inventory_balance(fiscal_period_id, stage)


@_make_tool
def fetch_allowance_movements_tool(fiscal_period_id: int) -> Tuple[int, int]:
    """Return (charges_expenses, deductions) for the allowance account.

    Args:
        fiscal_period_id: Primary-key id for the fiscal period.

    Returns:
        A tuple `(charges_expenses, deductions)` both expressed in thousands of
        USD.  This information is *not* required to answer the target question
        but is exposed to enlarge the tool space.
    """

    return fetch_allowance_movements(fiscal_period_id)


# Full toolbox offered to the agent
TOOLS = [
    list_companies_tool,
    list_fiscal_years_tool,
    get_fiscal_period_id_tool,
    fetch_allowance_balance_tool,
    calculate_percentage_change_tool,
    # –– decoys ––
    fetch_inventory_balance_tool,
    fetch_allowance_movements_tool,
]

# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent wired to the above toolset
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* instance ready for inference.

    Args:
        model_name:  Name/identifier of the chat model (e.g. "gpt-3.5-turbo").
        api_key:     API key for the underlying LLM provider (if required).
        api_base:    Optional base URL for self-hosted or proxy endpoints.

    Returns:
        Configured `ToolCallingAgent` instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning & tool-call traces
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – executed only at runtime
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set via env var)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Extract the final answer (robust against library version differences)
    final_answer: str
    if hasattr(run_result, "output"):
        final_answer = str(run_result.output).strip()
    else:  # fallback (older smolagents expose .answer)
        final_answer = str(getattr(run_result, "answer", "")).strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialize *all* attributes of run_result for easier debugging
    verbose_payload = {k: v for k, v in vars(run_result).items()}
    verbose_payload["final_answer"] = final_answer
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
