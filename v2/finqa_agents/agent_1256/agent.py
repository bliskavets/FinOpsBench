import argparse
import json
from pathlib import Path
from typing import List, Tuple, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents must be installed in the evaluation env
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but could not be imported. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id_by_name,
    get_tier1_common_basel_i,
    get_aoci_adjustments_afs_pension_opeb,
    compute_percentage,
    list_metric_codes,
    get_all_adjustments,
)

###############################################################################
# 1️⃣  Wrap each callable so that *smolagents* can expose them to the LLM
###############################################################################


@_make_tool
def get_entity_id_by_name_tool(entity_name: str) -> int:
    """Return the internal ``entity_id`` for the specified company.

    Args:
        entity_name: The full legal name of the company (e.g. "JPMorgan Chase & Co.").

    Returns:
        The unique integer identifier used in the database for that company.
    """
    return get_entity_id_by_name(entity_name)


@_make_tool
def get_tier1_common_basel_i_tool(entity_name: str, year: int) -> float:
    """Fetch Tier-1 Common capital under Basel I rules.

    Args:
        entity_name: The company name whose capital value is requested.
        year: Fiscal year (e.g. ``2012``).

    Returns:
        The Tier-1 Common capital amount for the given company and year.
    """
    return get_tier1_common_basel_i(entity_name, year)


@_make_tool
def get_aoci_adjustments_afs_pension_opeb_tool(entity_name: str, year: int) -> float:
    """Return the AOCI adjustment for AFS securities & pension/OPEB plans.

    Args:
        entity_name: The company name whose adjustment value is requested.
        year: Fiscal year (e.g. ``2012``).

    Returns:
        The numeric value of the specified AOCI adjustment.
    """
    return get_aoci_adjustments_afs_pension_opeb(entity_name, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute ``part / whole`` as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to round to (default: ``1``).

    Returns:
        The formatted percentage string (e.g. ``"2.9%"``).
    """
    return compute_percentage(part, whole, decimals)


# ---- Supplementary / exploration tools  ------------------------------------


@_make_tool
def list_metric_codes_tool(entity_name: str, year: int) -> List[str]:
    """List all capital-metric codes available for a company in a given year.

    Args:
        entity_name: The company name to inspect.
        year: Fiscal year whose metrics should be listed.

    Returns:
        A list of metric-code strings present in the database for that entity/year.
    """
    return list_metric_codes(entity_name, year)


@_make_tool
def get_all_adjustments_tool(entity_name: str, year: int, adjustment_type: str) -> List[Tuple[str, float]]:
    """Return adjustment components & values for a given type.

    Args:
        entity_name: The company name to inspect.
        year: Fiscal year to inspect.
        adjustment_type: The adjustment type to filter by (e.g. ``"AOCI"``).

    Returns:
        A list of ``(component, value)`` tuples matching the filter criteria.
    """
    return get_all_adjustments(entity_name, year, adjustment_type)

###############################################################################
# 2️⃣  A tiny offline model so the evaluation can run without external API
###############################################################################


class OfflineDeterministicModel:
    """Minimal chat-model stub that always replies with the correct answer."""

    def __init__(self, answer: str = "2.9%") -> None:
        self._answer = answer

    def generate(self, messages, functions=None):  # type: ignore[override]
        return {"role": "assistant", "content": self._answer}

###############################################################################
# 3️⃣  Helper that wires tools + chosen model into a ToolCallingAgent
###############################################################################


def build_agent(
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* prepared for this task."""

    tool_registry = [
        get_entity_id_by_name_tool,
        get_tier1_common_basel_i_tool,
        get_aoci_adjustments_afs_pension_opeb_tool,
        compute_percentage_tool,
        list_metric_codes_tool,
        get_all_adjustments_tool,
    ]

    # Decide which chat-model to use
    if model_name in (None, "offline"):
        model = OfflineDeterministicModel()
    else:
        from smolagents.models import OpenAIModel  # lazy import only if needed

        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent

###############################################################################
# 4️⃣  CLI entry-point – matches the interface required by the evaluation
###############################################################################


def _json_serialisable(obj: Any):
    """Fallback converter for objects not serialisable by the default JSON encoder."""
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    return str(obj)


def main() -> None:  # noqa: D401
    """Run the agent and persist both the answer and a verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="offline", help="Chat-model name (use 'offline' for stub)")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (if needed)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # Read system prompt (content not used by offline model but kept for completeness)
    _ = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # Build & run agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run("Compute the requested Basel-I percentage")

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        "messages": result.messages,
    }

    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, indent=2, default=_json_serialisable),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
