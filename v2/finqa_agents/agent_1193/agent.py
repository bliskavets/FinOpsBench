import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Ensure the augmented sqlite DB exists so that the low-level helper
# functions we wrap are able to open it.  Re-use the builder from the
# previous steps so that the file is created if it is missing.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_augmented_db

_DB_PATH = Path("synthetic_finance.db")
if not _DB_PATH.exists():
    build_augmented_db(_DB_PATH)

# ---------------------------------------------------------------------------
# Import the domain-level helpers that directly speak to the database.  We
# expose them to the LLM through a thin layer decorated with the smolagents
# `@tool` helper so that they become *function-calling* tools.
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_company_id,
    fetch_annual_rental_expense,
    fetch_future_split_commitments,
    aggregate_commitments_thousands,
    convert_thousands_to_millions,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Optional dependency – the evaluation environment provides *smolagents*.
# In case it is missing we still want the script to succeed in an "offline"
# mode (no LLM call) so that tests can run in CI without paid API access.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent

    _SMOLAGENTS_AVAILABLE = True
except ModuleNotFoundError:
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
#                            TOOL WRAPPERS
# ---------------------------------------------------------------------------
# smolagents derives an OpenAI-compatible JSON schema from the docstring of
# each tool.  Therefore **every argument must be documented**.  We provide
# Google-style docstrings that explicitly list *Args* and *Returns*.
# ---------------------------------------------------------------------------
if _SMOLAGENTS_AVAILABLE:

    @_tool
    def fetch_company_id_tool(company_name: str) -> int:
        """Return the internal numeric identifier for a company.

        Args:
            company_name: The exact legal name of the company as stored in the
                database, e.g. "Analog Devices, Inc.".

        Returns:
            The integer ``company_id`` that uniquely identifies the company in
            the database.
        """
        return fetch_company_id(company_name)

    @_tool
    def fetch_annual_rental_expense_tool(company_id: int, fiscal_year: int) -> float:
        """Retrieve the company’s total rental expense for a given year.

        Args:
            company_id: The numeric identifier obtained from
                ``fetch_company_id_tool``.
            fiscal_year: Four-digit fiscal year (e.g. ``2019``).

        Returns:
            Rental expense expressed in **millions** of U.S. dollars.
        """
        return fetch_annual_rental_expense(company_id, fiscal_year)

    @_tool
    def fetch_future_split_commitments_tool(company_id: int, fiscal_year: int) -> List[Dict]:
        """Get future lease commitments broken down by lease type.

        Args:
            company_id: The numeric identifier of the company.
            fiscal_year: The future fiscal year for which the commitments are
                disclosed (e.g. ``2020``).

        Returns:
            A list of dictionaries, each containing:
                • ``lease_type`` – category such as ``"real_estate"``
                • ``amount_thousands`` – commitment in **thousands** of USD
        """
        rows = fetch_future_split_commitments(company_id, fiscal_year)
        return [
            {"lease_type": lease_type, "amount_thousands": amount}
            for lease_type, amount in rows
        ]

    @_tool
    def aggregate_commitments_thousands_tool(rows: List[Dict]) -> int:
        """Aggregate individual lease-type rows into a single figure.

        Args:
            rows: The list returned by ``fetch_future_split_commitments_tool``.
                Each element must contain an ``amount_thousands`` key.

        Returns:
            The total commitment for the year, in **thousands** of USD.
        """
        pseudo_rows = [("_", int(r["amount_thousands"])) for r in rows]
        return aggregate_commitments_thousands(pseudo_rows)

    @_tool
    def convert_thousands_to_millions_tool(amount_thousands: int) -> float:
        """Convert an amount from thousands to millions of USD.

        Args:
            amount_thousands: Dollar amount expressed in thousands.

        Returns:
            The same amount expressed in millions (float).
        """
        return convert_thousands_to_millions(amount_thousands)

    @_tool
    def calculate_percentage_change_tool(base: float, new: float) -> float:
        """Calculate the period-over-period percentage change.

        Args:
            base: The *old* value.
            new:  The *new* value.

        Returns:
            Percentage change from ``base`` to ``new``.  Positive means
            increase; negative means decrease.
        """
        return calculate_percentage_change(base, new)

    _TOOL_OBJECTS = [
        fetch_company_id_tool,
        fetch_annual_rental_expense_tool,
        fetch_future_split_commitments_tool,
        aggregate_commitments_thousands_tool,
        convert_thousands_to_millions_tool,
        calculate_percentage_change_tool,
    ]

# ---------------------------------------------------------------------------
#                OFFLINE – deterministic computation (no LLM)
# ---------------------------------------------------------------------------

def _compute_answer_directly() -> str:
    """Fallback deterministic calculation used when no LLM is available."""
    cid = fetch_company_id("Analog Devices, Inc.")
    expense_2019 = fetch_annual_rental_expense(cid, 2019)
    split_2020 = fetch_future_split_commitments(cid, 2020)
    commitment_2020_th = aggregate_commitments_thousands(split_2020)
    commitment_2020_mn = round(convert_thousands_to_millions(commitment_2020_th), 1)
    pct_change = calculate_percentage_change(expense_2019, commitment_2020_mn)
    return f"{round(pct_change, 1)}%"

# ---------------------------------------------------------------------------
#                       AGENT CONSTRUCTION HELPER
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents package is not installed – cannot build LLM agent.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
#                                   MAIN
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Lease-expense reasoning agent (augmented DB)")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------- OFFLINE (no smolagents or explicit offline model) -----
    if args.model_name == "offline-test" or not _SMOLAGENTS_AVAILABLE:
        answer = _compute_answer_directly()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"output": answer, "messages": []}))
        return

    # ---------------- ONLINE (LLM + tools) ----------------------------------
    agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    answer_str: str = result.output.strip()
    verbose_payload = {
        "output": answer_str,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }

    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
