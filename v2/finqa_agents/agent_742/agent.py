import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the evaluation env must provide it
    raise ImportError(
        "The 'smolagents' Python package is required to run the agent. "
        "Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    aggregate_vehicle_counts,
    compute_ratio,
    get_average_downtime,
    get_fuel_mix_for_unit,
    get_vehicle_count_for_unit,
    list_business_units,
    list_fleet_lines,
)

###############################################################################
# Tool wrappers exposed to the LLM                                            #
###############################################################################


@_make_tool
def list_business_units_tool() -> List[str]:
    """Return the names of all business units in the company."""

    return list_business_units()


@_make_tool
def list_fleet_lines_tool() -> List[str]:
    """Return the names of all fleet lines (e.g., "residential")."""

    return list_fleet_lines()


@_make_tool
def get_vehicle_count_for_unit_tool(unit_name: str, line_name: str) -> Optional[int]:
    """Return the vehicle count for a business-unit / fleet-line pair.

    Args:
        unit_name: The *exact* name of the business unit (case-sensitive).
        line_name: The *exact* name of the fleet line (case-sensitive).

    Returns:
        The number of vehicles recorded for the given combination, or ``None``
        if no such record exists in the database.
    """

    return get_vehicle_count_for_unit(unit_name, line_name)


@_make_tool
def aggregate_vehicle_counts_tool(line_name: str) -> int:
    """Return the company-wide vehicle count for a fleet line.

    Args:
        line_name: Fleet line whose vehicles should be summed across all units.

    Returns:
        The total number of vehicles for ``line_name``.
    """

    return aggregate_vehicle_counts(line_name)


@_make_tool
def compute_ratio_tool(numerator: int, denominator: int, round_to: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to *round_to* decimals.

    Args:
        numerator: The dividend.
        denominator: The divisor — must not be zero.
        round_to: Number of decimal places to round the result to (default 2).

    Returns:
        The ratio ``numerator / denominator`` rounded accordingly.
    """

    return compute_ratio(numerator, denominator, round_to=round_to)


# ----------------------------- Distractor tools -----------------------------


@_make_tool
def get_fuel_mix_for_unit_tool(unit_name: str) -> Dict[str, float]:
    """Return the percentage fuel mix for a business unit (decoy).

    Args:
        unit_name: The name of the business unit.

    Returns:
        Mapping of fuel type (e.g., "diesel") to its percentage share.
    """

    return get_fuel_mix_for_unit(unit_name)


@_make_tool
def get_average_downtime_tool(line_name: str) -> Optional[float]:
    """Return average maintenance downtime for a fleet line (decoy).

    Args:
        line_name: The fleet line for which downtime is requested.

    Returns:
        Average downtime in days, or ``None`` if unavailable.
    """

    return get_average_downtime(line_name)


# ---------------------------------------------------------------------------
# Helper – build ToolCallingAgent
# ---------------------------------------------------------------------------


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to all tools."""

    tool_objects = [
        list_business_units_tool,
        list_fleet_lines_tool,
        get_vehicle_count_for_unit_tool,
        aggregate_vehicle_counts_tool,
        compute_ratio_tool,
        get_fuel_mix_for_unit_tool,   # decoy
        get_average_downtime_tool,    # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def _serialisable(obj: Any) -> Any:
    """Fallback converter when *obj* is not JSON-serialisable by default."""

    try:
        return obj.__dict__
    except AttributeError:
        return str(obj)


def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the fleet-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var recommended)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL, if any")
    parser.add_argument("--output", required=True, help="Path to write the agent's *final answer*")
    parser.add_argument("--output_verbose", required=True, help="Path to write a JSON log of the full run")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # smolagents returns a dataclass with .output & .messages

    final_answer: str = str(getattr(result, "output", "")).strip()
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": getattr(result, "messages", None),
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=_serialisable, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
