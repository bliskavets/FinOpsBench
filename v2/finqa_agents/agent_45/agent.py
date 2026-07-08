import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_on_date,
    list_asset_categories,
    get_assets_by_category,
    list_liabilities,  # distraction
    get_fx_rates,      # distraction
    sum_amounts,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Optional dependency – smolagents (only needed in LLM mode)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – evaluation env is expected to have it
    ToolCallingAgent = None  # type: ignore

###############################################################################
#                               OFFLINE SOLUTION                              #
###############################################################################

def _offline_solution() -> str:
    """Return the deterministic ground-truth answer without using an LLM."""

    # 1️⃣  Locate acquisitions on the relevant date
    acquisitions = list_acquisitions_on_date("2007-01-29")
    if not acquisitions:
        raise RuntimeError("No acquisitions found on 2007-01-29 – DB corrupt")

    # 2️⃣  Pick the ICOS deal (fallback to first row for resilience)
    icos = next((a for a in acquisitions if "icos" in a["company_name"].lower()), acquisitions[0])
    acq_id = icos["id"]
    total_purchase_price = icos["total_purchase_price"]

    # 3️⃣  Obtain goodwill assets & sum them
    goodwill_rows = get_assets_by_category(acq_id, "Goodwill")
    goodwill_total = sum_amounts(goodwill_rows, value_key="amount")

    # 4️⃣  Compute percentage rounded to 1 decimal place
    pct = compute_percentage(goodwill_total, total_purchase_price, decimals=1)
    return str(pct)

###############################################################################
#                        BUILD A smolagents TOOL AGENT                        #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    """Create and return a ToolCallingAgent wired to our toolset."""

    if ToolCallingAgent is None:
        raise RuntimeError("`smolagents` is not installed – cannot run LLM mode.")

    # -------------------------  Tool wrappers  -----------------------------
    @_make_tool
    def list_acquisitions_on_date_tool(date_iso: str) -> List[Dict[str, str]]:
        """Return acquisitions occurring on a specific date.

        Args:
            date_iso: Date in ISO format (YYYY-MM-DD), e.g. "2007-01-29".
        Returns:
            A list of dicts with keys ``id``, ``company_name`` and ``total_purchase_price``.
        """
        return list_acquisitions_on_date(date_iso)

    @_make_tool
    def list_asset_categories_tool() -> List[str]:
        """Return all asset category names present in the database.

        Returns:
            A list of category names.
        """
        return list_asset_categories()

    @_make_tool
    def get_assets_by_category_tool(acquisition_id: int, category_name: str) -> List[Dict[str, float]]:
        """Return asset rows for *category_name* within an acquisition.

        Args:
            acquisition_id: Numeric identifier of the acquisition.
            category_name:  Name of the asset category (case-insensitive).
        Returns:
            A list of dicts with keys ``asset_name`` and ``amount``.
        """
        return get_assets_by_category(acquisition_id, category_name)

    # ---------------------------  Distraction tools  -------------------------
    @_make_tool
    def list_liabilities_tool(acquisition_id: int) -> List[Dict[str, float]]:
        """Return liability rows for an acquisition (mostly noise).

        Args:
            acquisition_id: Unique identifier of the acquisition whose liabilities are requested.
        Returns:
            A list of dicts with keys ``liability_name`` and ``amount``.
        """
        return list_liabilities(acquisition_id)

    @_make_tool
    def get_fx_rates_tool(date_iso: str) -> List[Dict[str, float]]:
        """Return FX rates for a given date (irrelevant to the task).

        Args:
            date_iso: Date in ISO format (YYYY-MM-DD).
        Returns:
            A list of dicts with keys ``currency`` and ``rate``.
        """
        return get_fx_rates(date_iso)

    # ---------------------------  Helper tools  -----------------------------
    @_make_tool
    def sum_amounts_tool(amounts: List[float]) -> float:
        """Sum a list of numeric amounts.

        Args:
            amounts: List of numeric values.
        Returns:
            The sum of ``amounts`` rounded to 4 decimals.
        """
        return round(sum(amounts), 4)

    @_make_tool
    def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
        """Compute (numerator / denominator) × 100.

        Args:
            numerator: Numerator of the fraction.
            denominator: Denominator of the fraction (must be non-zero).
            decimals: Number of decimal places to round to (default 1).
        Returns:
            The percentage rounded to ``decimals`` places.
        """
        return compute_percentage(numerator, denominator, decimals)

    # Build the agent
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=[
            list_acquisitions_on_date_tool,
            list_asset_categories_tool,
            get_assets_by_category_tool,
            list_liabilities_tool,   # decoy
            get_fx_rates_tool,       # decoy
            sum_amounts_tool,
            compute_percentage_tool,
        ],
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    return agent

###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent (smolagents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store full interaction dump")
    parser.add_argument("--model_name", default="offline", help="LLM model identifier or 'offline'")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API endpoint")
    args = parser.parse_args()

    # --------------------------  OFFLINE deterministic  ----------------------
    if args.model_name.lower() == "offline" or ToolCallingAgent is None:
        answer = _offline_solution()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "offline", "answer": answer}))
        return

    # ------------------------------  LLM path  -------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()
    agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)

    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # Persist outputs
    Path(args.output).write_text(final_answer)
    try:
        verbose_json = json.dumps(run_result.model_dump(), default=str)
    except Exception:
        verbose_json = json.dumps({"result": str(run_result)})
    Path(args.output_verbose).write_text(verbose_json)


if __name__ == "__main__":
    main()
