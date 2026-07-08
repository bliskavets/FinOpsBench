import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ─────────────────────────────────────────────────────────────────────────────
# Optional dependency on *smolagents*                                           
# ─────────────────────────────────────────────────────────────────────────────
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – library absent in some eval envs
    _SMOLAGENTS_AVAILABLE = False

# ─────────────────────────────────────────────────────────────────────────────
# Domain-specific logic (augmented tool layer)                                  
# ─────────────────────────────────────────────────────────────────────────────
from tools_augmented import (
    fetch_tax_component_value,
    list_tax_components,
    calculate_sum,
    calculate_difference,
    format_percentage,
    fetch_tax_adjustment_impact,
    list_tax_adjustments,
)

###############################################################################
# 1️⃣  Wrap *domain* functions so the LLM can call them via *smolagents*      #
###############################################################################
# NOTE:  In smolagents every decorated function **must** have a docstring that
#        documents all parameters under an "Args:" (or "Parameters:") section
#        to allow automatic JSON-schema generation.  Missing entries will raise
#        runtime errors.                                                       
###############################################################################
if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def fetch_tax_component_value_tool(year: int, component: str) -> float:
        """Return the percentage value of one tax-rate component.

        Args:
            year: Calendar year of interest (e.g. ``2003``).
            component: Component label (e.g. ``"statutory"``).

        Returns:
            Percentage value (e.g. ``35.0`` for 35.0%).
        """
        return fetch_tax_component_value(year, component)


    @_make_tool
    def list_tax_components_tool(year: int) -> dict:
        """Return a mapping of *all* tax-rate components for the given year.

        Args:
            year: Calendar year (e.g. ``2002``).

        Returns:
            Dict mapping ``component → percentage``.
        """
        return list_tax_components(year)


    @_make_tool
    def calculate_sum_tool(values: List[float]) -> float:
        """Add up numeric values.

        Args:
            values: List of numbers expressed in percentage points.

        Returns:
            Arithmetic sum of the supplied *values*.
        """
        return calculate_sum(values)


    @_make_tool
    def calculate_difference_tool(current: float, previous: float) -> float:
        """Compute *current − previous*.

        Args:
            current: The newer / current value.
            previous: The older / baseline value.

        Returns:
            Signed difference (*current − previous*).
        """
        return calculate_difference(current, previous)


    @_make_tool
    def format_percentage_tool(value: float, decimals: int = 1) -> str:
        """Convert a numeric value to a percentage string.

        Args:
            value: Numeric value in percentage points (e.g. ``-5.5``).
            decimals: Number of decimal places to include (default ``1``).

        Returns:
            Formatted percentage string (e.g. ``"-5.5%"``).
        """
        return format_percentage(value, decimals)

    # ────────────────────────────────────────────────────────────────────
    # Decoy tools – *not* required for the optimal solution path         
    # ────────────────────────────────────────────────────────────────────
    @_make_tool
    def fetch_tax_adjustment_impact_tool(year: int, adj_code: str) -> float:
        """Return the recorded impact of a specific tax adjustment (decoy).

        Args:
            year: Calendar year.
            adj_code: Adjustment code (e.g. ``"UK_SUPP"``).

        Returns:
            Impact in percentage points.
        """
        return fetch_tax_adjustment_impact(year, adj_code)


    @_make_tool
    def list_tax_adjustments_tool(year: int) -> list:
        """List *all* tax adjustments for the given year (decoy).

        Args:
            year: Calendar year.

        Returns:
            List of adjustment records (dicts).
        """
        return list_tax_adjustments(year)

###############################################################################
# 2️⃣  Deterministic (offline) computation path – no LLM required            #
###############################################################################

def _deterministic_answer() -> str:
    """Compute the answer locally using the Python tool layer."""
    rate_2002 = calculate_sum(list(list_tax_components(2002).values()))
    rate_2003 = calculate_sum(list(list_tax_components(2003).values()))
    diff = calculate_difference(rate_2003, rate_2002)
    return format_percentage(diff, decimals=1)

###############################################################################
# 3️⃣  Build a smolagents ToolCallingAgent when requested                    #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("The 'smolagents' package is not installed – cannot build an LLM agent.")

    tools = [
        fetch_tax_component_value_tool,
        list_tax_components_tool,
        calculate_sum_tool,
        calculate_difference_tool,
        format_percentage_tool,
        # decoys
        fetch_tax_adjustment_impact_tool,
        list_tax_adjustments_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
    )

###############################################################################
# 4️⃣  Helper: make any object JSON-serialisable                             #
###############################################################################

def _json_safe(obj: Any) -> Any:  # noqa: ANN401
    """Best-effort conversion so that ``json.dumps`` succeeds."""
    try:
        json.dumps(obj)  # type: ignore[arg-type]
        return obj
    except TypeError:
        if hasattr(obj, "to_dict"):
            return _json_safe(obj.to_dict())
        if isinstance(obj, list):
            return [_json_safe(i) for i in obj]
        if isinstance(obj, dict):
            return {k: _json_safe(v) for k, v in obj.items()}
        return str(obj)

###############################################################################
# 5️⃣  CLI entry-point                                                      #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent (stub or live LLM) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (tax-rate question).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / debug info")
    parser.add_argument("--model_name", default="stub", help="LLM model name. Use 'stub' for offline mode.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL")
    args = parser.parse_args()

    # Read system prompt (kept for parity – not used in stub mode)
    system_prompt = Path(args.system_prompt_file).read_text()

    # ────────────────────────────────────────────────────────────────────
    # STUB path – no external calls                                      
    # ────────────────────────────────────────────────────────────────────
    if args.model_name.lower() == "stub":
        answer = _deterministic_answer()
        verbose_payload: Any = {
            "mode": "stub",
            "answer": answer,
        }

    # ────────────────────────────────────────────────────────────────────
    # Live LLM path – delegate reasoning to smolagents                   
    # ────────────────────────────────────────────────────────────────────
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)

        answer = str(getattr(result, "output", result)).strip()
        messages = getattr(result, "messages", [])

        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "messages": _json_safe(messages),
        }

    # Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
