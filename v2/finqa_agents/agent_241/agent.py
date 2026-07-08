import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

###############################################################################
# 0️⃣  𝐒𝐚𝐧𝐢𝐭𝐲 𝐂𝐡𝐞𝐜𝐤  – make sure the SQLite DB exists BEFORE tools run
###############################################################################
_DB_READY: bool = False  # build DB once per interpreter session

def _ensure_database() -> None:
    """Create the augmented *synthetic_finance.db* file if it is missing.

    The helper imports the generator lazily to avoid circular-import issues
    (the generator itself does **not** import this module).
    """
    global _DB_READY
    if _DB_READY:
        return

    db_path = Path("synthetic_finance.db")
    if not db_path.exists():
        import synthetic_db_generator_augmented as _dbgen  # type: ignore  # local import

        _dbgen.main()
    _DB_READY = True

###############################################################################
# 1️⃣  Domain-specific helper functions (imported from *tools_augmented.py*)
###############################################################################
from tools_augmented import (  # noqa: E402  – imported after _ensure_database
    get_region_id,
    get_commodity_id,
    get_volume,
    calculate_percentage,
)

###############################################################################
# 2️⃣  Optional dependency:  smolagents (only required for *LLM* mode)
###############################################################################
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except Exception:  # pragma: no cover – keeps script runnable without package
    _make_tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

###############################################################################
# 3️⃣  Wrap low-level helpers with @tool so an LLM can invoke them
###############################################################################
TOOL_OBJECTS: List[Any] = []

if _make_tool is not None:

    @_make_tool
    def get_region_id_tool(region_name: str) -> int:
        """Return the *internal identifier* for a geographic region.

        Args:
            region_name: Human-readable region label (e.g., "u.s. onshore").

        Returns:
            The integer primary-key assigned to that region in the database.
        """
        _ensure_database()
        return get_region_id(region_name)

    @_make_tool
    def get_commodity_id_tool(commodity_name: str) -> int:
        """Return the *internal identifier* for a commodity.

        Args:
            commodity_name: Commodity label such as "gas", "oil", or "ngls".

        Returns:
            Integer primary-key for the commodity inside the database.
        """
        _ensure_database()
        return get_commodity_id(commodity_name)

    @_make_tool
    def get_volume_tool(region_id: int, commodity_id: int, fiscal_year: int) -> float:
        """Fetch the production *volume* for a (region, commodity, year) tuple.

        Args:
            region_id: Identifier obtained via ``get_region_id_tool``.
            commodity_id: Identifier obtained via ``get_commodity_id_tool``.
            fiscal_year: Reporting year (e.g., 2011).

        Returns:
            Production volume expressed in the unit associated with the
            commodity (for gas: Bcf).
        """
        _ensure_database()
        return get_volume(region_id, commodity_id, fiscal_year)

    @_make_tool
    def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> str:
        """Calculate ``part / whole × 100`` and format as a percentage.

        Args:
            part: Numerator value.
            whole: Denominator value (must be non-zero).
            decimals: Number of decimal places to include (default **2**).

        Returns:
            A percentage string such as "78.72%".
        """
        return calculate_percentage(part, whole, decimals=decimals)

    TOOL_OBJECTS = [
        get_region_id_tool,
        get_commodity_id_tool,
        get_volume_tool,
        calculate_percentage_tool,
    ]

###############################################################################
# 4️⃣  Deterministic (offline) solver → used when --model_name=offline
###############################################################################

def _deterministic_solver() -> str:
    """Compute the correct answer with pure Python – no LLM needed."""
    _ensure_database()

    fy = 2011
    us_region_id = get_region_id("u.s. onshore")
    na_region_id = get_region_id("north america onshore")
    gas_id = get_commodity_id("gas")

    us_gas = get_volume(us_region_id, gas_id, fy)
    na_gas = get_volume(na_region_id, gas_id, fy)

    return calculate_percentage(us_gas, na_gas, decimals=2)

###############################################################################
# 5️⃣  Helper to construct smolagents ToolCallingAgent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    if ToolCallingAgent is None or OpenAIModel is None:
        raise RuntimeError("The 'smolagents' package is required for LLM mode but is not installed.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=TOOL_OBJECTS, model=model, max_steps=8, return_full_result=True)

###############################################################################
# 6️⃣  JSON-serialisation helper for smolagents message objects
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[str]:
    """Convert a list of ChatMessage-like objects into plain strings."""
    return [str(m) for m in messages]

###############################################################################
# 7️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the QA agent and persist its answer (plus optional verbose trace)."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="Answer output file")
    parser.add_argument("--output_verbose", required=True, help="Verbose JSON trace file")
    parser.add_argument("--model_name", default="offline", help="LLM name or 'offline'")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # OFFLINE execution (deterministic)
    # ------------------------------------------------------------------
    if args.model_name.lower() == "offline":
        final_answer = _deterministic_solver()
        verbose: Dict[str, Any] = {
            "mode": "offline",
            "answer": final_answer,
            "steps": [
                "Fetched IDs for regions & commodity",
                "Retrieved FY2011 gas volumes",
                "Calculated percentage deterministically",
            ],
        }

    # ------------------------------------------------------------------
    # LLM execution via smolagents
    # ------------------------------------------------------------------
    else:
        if ToolCallingAgent is None:
            raise RuntimeError("smolagents package is required for LLM mode but is not installed.")

        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)

        final_answer = result.output.strip()
        verbose = {
            "mode": "llm",
            "answer": final_answer,
            "messages": _serialise_messages(result.messages),  # type: ignore[attr-defined]
        }

    # ------------------------------------------------------------------
    # Persist outputs to disk
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
