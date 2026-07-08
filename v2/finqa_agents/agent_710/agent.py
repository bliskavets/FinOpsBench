import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Attempt to import smolagents at runtime.  If the package (or network/API
# credentials) is unavailable we will fall back to a deterministic, non-LLM
# execution path so that the whole script remains runnable in any environment.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – keep the script working offline
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_gaap_nonoperating_income,
    list_nci_impacts,
    list_nonoperating_adjustments,
    sum_values,
    calculate_percentage,
)

################################################################################
# smolagents wrappers – turn plain python functions into JSON-schema tools ######
################################################################################
_TOOL_OBJECTS: List[Any] = []
if _SMOLAGENTS_AVAILABLE:

    @_tool
    def get_gaap_nonoperating_income_tool(year: int) -> float:  # noqa: D401
        """Return GAAP non-operating income (expense) for *year*.

        Args:
            year: Fiscal year (e.g., 2013).

        Returns:
            The GAAP non-operating income (expense) in millions of USD.
        """
        return get_gaap_nonoperating_income(year)

    @_tool
    def list_nci_impacts_tool(year: int) -> List[Dict[str, float]]:  # noqa: D401
        """List individual NCI impacts for *year*.

        Args:
            year: Fiscal year.

        Returns:
            A list of dictionaries with keys ``impact_name`` and ``value``.
        """
        return list_nci_impacts(year)

    @_tool
    def list_nonoperating_adjustments_tool(year: int) -> List[Dict[str, float]]:  # noqa: D401
        """Return management's non-operating adjustments for *year*.

        Args:
            year: Fiscal year.

        Returns:
            A list of adjustment dictionaries each containing ``adj_name`` and
            ``value`` (millions of USD).
        """
        return list_nonoperating_adjustments(year)

    @_tool
    def sum_values_tool(items: List[Dict[str, float]], key: str = "value") -> float:  # noqa: D401
        """Sum the numeric *key* across *items*.

        Args:
            items: List of dictionaries holding numeric fields.
            key:   Field name to sum (default ``"value"``).

        Returns:
            The arithmetic sum of the specified field values.
        """
        return sum_values(items, key=key)

    @_tool
    def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 2) -> str:  # noqa: D401
        """Convert *numerator/denominator* to a percentage string.

        Args:
            numerator: Numerator of the ratio.
            denominator: Denominator of the ratio.
            decimals: Number of decimal places (default 2).

        Returns:
            Percentage string rounded *up* to the given decimals, e.g. ``"6.04%"``.
        """
        return calculate_percentage(numerator, denominator, decimals=decimals)

    _TOOL_OBJECTS = [
        get_gaap_nonoperating_income_tool,
        list_nci_impacts_tool,
        list_nonoperating_adjustments_tool,
        sum_values_tool,
        calculate_percentage_tool,
    ]

###############################################
# Deterministic fall-back (no LLM / no API key)
###############################################

def _deterministic_solution() -> Dict[str, Any]:
    """Reproduce the canonical numeric calculation for the 2013 question."""
    trace: List[Dict[str, Any]] = []

    # 1️⃣  Denominator – GAAP value
    gaap_val = get_gaap_nonoperating_income(2013)
    trace.append({"step": "fetch_gaap", "value": gaap_val})

    # 2️⃣  Numerator – rebuild adjusted value
    nci_total = sum_values(list_nci_impacts(2013))
    trace.append({"step": "sum_nci", "value": nci_total})

    adj_total = sum_values(list_nonoperating_adjustments(2013))
    trace.append({"step": "sum_adjs", "value": adj_total})

    adjusted_val = gaap_val - nci_total + adj_total
    trace.append({"step": "compute_adjusted", "value": adjusted_val})

    # 3️⃣  Percentage
    pct = calculate_percentage(adjusted_val, gaap_val, decimals=2)
    trace.append({"step": "pct", "value": pct})

    return {"answer": pct, "trace": trace}

###############################################
# Helper to build an LLM agent when requested
###############################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents library is not installed.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###################
# CLI entry-point #
###################

def main() -> None:  # noqa: D401
    """Run the agent (LLM or deterministic) and persist its output."""

    parser = argparse.ArgumentParser(description="BlackRock QA agent – non-operating income percentage (2013)")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # Decide whether to rely on an LLM (requires both smolagents *and* an API key)
    use_llm = _SMOLAGENTS_AVAILABLE and args.api_key not in (None, "", "null", "None")

    if not use_llm:
        result = _deterministic_solution()
        final_answer = result["answer"].strip()
        verbose_payload = result
    else:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(system_prompt)

        final_answer = str(run_result.output).strip()
        verbose_payload = {
            "answer": final_answer,
            "messages": run_result.messages,  # Preserve the conversation for debugging
        }

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
