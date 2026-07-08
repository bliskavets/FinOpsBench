import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional

# ---------------------------------------------------------------------------
# Public **domain** tools coming from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_tax_balance_snapshots,
    get_snapshot_amount_thousands,
    list_snapshot_components,     # – decoy
    list_tax_movements_for_year,  # – decoy
    get_tax_movement_value,       # – decoy
)

# ---------------------------------------------------------------------------
# Attempt to import *smolagents*.  In environments where the package is not
# available we transparently fall back to a deterministic (offline) pathway
# that solves the task without any LLM calls.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
    _SMOLAGENTS_OK = True
except ImportError:  # pragma: no cover – evaluation environment provides it
    _SMOLAGENTS_OK = False

###############################################################################
# OFF-LINE (no-network) deterministic solution
###############################################################################

def _offline_answer() -> str:
    """Compute the requested net change *without* any LLM involvement.

    Returns
    -------
    str
        The net change between the opening 2007 and closing 2008 balances
        expressed in **thousands** of USD, formatted as a plain string.
    """

    def _pick_snapshot(snapshots: List[Dict], year: int, keyword: str) -> int:
        kw = keyword.lower()
        for row in snapshots:
            if row["fiscal_year"] == year and kw in row["balance_date"].lower():
                return row["snapshot_id"]
        raise RuntimeError("Required snapshot missing – database inconsistent.")

    snaps = list_tax_balance_snapshots()
    open_id = _pick_snapshot(snaps, 2007, "june 1 2007")
    close_id = _pick_snapshot(snaps, 2008, "may 31 2008")

    open_amt = get_snapshot_amount_thousands(open_id)
    close_amt = get_snapshot_amount_thousands(close_id)
    return str(close_amt - open_amt)

###############################################################################
# Helper – JSON-serialisable conversion (for verbose output)
###############################################################################

def _js(obj: Any) -> Any:
    """Recursively convert *obj* into JSON-serialisable primitives."""
    if isinstance(obj, (str, int, float, bool, type(None))):
        return obj
    if isinstance(obj, (list, tuple)):
        return [_js(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _js(v) for k, v in obj.items()}
    for attr in ("model_dump", "dict", "to_dict"):
        if hasattr(obj, attr):
            try:
                return _js(getattr(obj, attr)())
            except Exception:  # noqa: BLE001
                pass
    return str(obj)

###############################################################################
# LLM pathway – build a *smolagents* ToolCallingAgent wired to our functions
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if not _SMOLAGENTS_OK:
        raise RuntimeError("smolagents is not installed – cannot run in LLM mode.")

    # ---------------------------------------------------------------------
    # Core tools (needed for the optimal reasoning chain)
    # ---------------------------------------------------------------------

    @_make_tool
    def list_tax_balance_snapshots_tool() -> List[Dict]:
        """List metadata for **every** tax-benefit snapshot that exists.

        Returns:
            List[Dict]: each dict has keys ``snapshot_id``, ``fiscal_year`` and
            ``balance_date``.
        """
        return list_tax_balance_snapshots()

    @_make_tool
    def get_snapshot_amount_thousands_tool(snapshot_id: int) -> int:  # noqa: D401
        """Return the monetary amount (in thousands USD) for a snapshot.

        Args:
            snapshot_id (int): Identifier obtained from
                ``list_tax_balance_snapshots``.

        Returns:
            int: Amount in *thousands* of USD referring to the given snapshot.
        """
        return get_snapshot_amount_thousands(snapshot_id)

    # ---------------------------------------------------------------------
    # Supplementary / distraction tools – *not* needed for correct answer
    # ---------------------------------------------------------------------

    @_make_tool
    def list_snapshot_components_tool(snapshot_id: int):
        """Break a snapshot into components (DECOY).

        Args:
            snapshot_id (int): Snapshot identifier.

        Returns:
            List[Tuple[str, int]]: Tuples of (component_type, value_thousands).
        """
        return list_snapshot_components(snapshot_id)

    @_make_tool
    def list_tax_movements_for_year_tool(fiscal_year: int):
        """List all movement entries for a fiscal year (DECOY).

        Args:
            fiscal_year (int): Fiscal year of interest.

        Returns:
            List[Dict]: Dicts with ``entry_id``, ``description``,
            ``value_thousands`` and ``sign``.
        """
        return list_tax_movements_for_year(fiscal_year)

    @_make_tool
    def get_tax_movement_value_tool(entry_id: int):
        """Get (value_thousands, sign) for a movement entry (DECOY).

        Args:
            entry_id (int): Identifier obtained from
                ``list_tax_movements_for_year``.

        Returns:
            Tuple[int, str]: Tuple of the value in thousands and its sign.
        """
        return get_tax_movement_value(entry_id)

    tools = [
        list_tax_balance_snapshots_tool,
        get_snapshot_amount_thousands_tool,
        list_snapshot_components_tool,
        list_tax_movements_for_year_tool,
        get_tax_movement_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=0,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="offline")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # -------------------- OFF-LINE branch (default) ----------------------
    if args.model_name.lower() == "offline":
        answer = _offline_answer()
        verbose: Dict[str, Any] = {"mode": "offline", "answer": answer}
    # --------------------- LLM branch -----------------------------------
    else:
        if not _SMOLAGENTS_OK:
            raise RuntimeError("smolagents package missing – cannot run LLM mode.")

        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)

        answer = str(result.output).strip()
        verbose = {
            "mode": "llm",
            "answer": answer,
            "messages": _js(result.messages),  # type: ignore[attr-defined]
        }

    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
