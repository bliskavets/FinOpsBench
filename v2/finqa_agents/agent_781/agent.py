import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# ---------------------------------------------------------------------------
# Domain-specific business-logic coming from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_cruise_line_profile,
    list_ship_names_for_cruise_line,
    get_ship_spec,
    list_route_regions_for_ship,
    get_ship_gross_tonnage,
)

# ---------------------------------------------------------------------------
# smolagents – make the file runnable even if the package is absent
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – local / CI environment without smolagents

    def _make_tool(fn):  # type: ignore
        """No-op decorator used when *smolagents* is unavailable."""

        return fn


# =========================
# Tool wrappers (annotated)
# =========================


@_make_tool
def get_cruise_line_profile_tool(line_name: str) -> Dict[str, Any]:
    """Return basic profile data for a cruise line.

    Args:
        line_name: Official name of the cruise line (e.g. ``"TUI Cruises"``).

    Returns:
        A dictionary with keys ``id``, ``headquarters`` and ``year_founded``.
        If the cruise line is not found an empty dict is returned.
    """

    return get_cruise_line_profile(line_name)


@_make_tool
def list_ship_names_for_cruise_line_tool(line_name: str) -> List[str]:
    """List the ships that belong to a cruise line.

    Args:
        line_name: Official name of the cruise line.

    Returns:
        Alphabetically-sorted list of ship names (empty list if none).
    """

    return list_ship_names_for_cruise_line(line_name)


@_make_tool
def get_ship_spec_tool(ship_name: str, spec_key: str) -> Any:  # noqa: ANN401 – dynamic
    """Retrieve a technical specification for a ship.

    Args:
        ship_name: Name of the vessel (e.g. ``"Mein Schiff 1"``).
        spec_key:  Specification key you want (e.g. ``"berth_capacity"``).

    Returns:
        The stored value (``int`` when numeric, otherwise ``str``). ``None`` if
        the spec or ship is missing.
    """

    return get_ship_spec(ship_name, spec_key)


# ---------------- Distractor helpers (not needed for the optimal plan) -----


@_make_tool
def list_route_regions_for_ship_tool(ship_name: str) -> List[str]:
    """Return geographic regions a ship sails to.

    Args:
        ship_name: Name of the vessel whose routes you want to inspect.

    Returns:
        A list with distinct region names (may be empty).
    """

    return list_route_regions_for_ship(ship_name)


@_make_tool
def get_ship_gross_tonnage_tool(ship_name: str) -> Optional[int]:
    """Return the gross tonnage of a ship (decoy data).

    Args:
        ship_name: Name of the vessel.

    Returns:
        Gross tonnage as an ``int`` if known, otherwise ``None``.
    """

    return get_ship_gross_tonnage(ship_name)


# The list of tool objects that will be handed over to *smolagents* when an
# LLM is used.  Having this in one place keeps the "offline" path simpler.
_SMOLAGENT_TOOLS = [
    get_cruise_line_profile_tool,
    list_ship_names_for_cruise_line_tool,
    get_ship_spec_tool,
    list_route_regions_for_ship_tool,
    get_ship_gross_tonnage_tool,
]

# ---------------------------------------------------------------------------
# OFF-LINE deterministic answer – used when no LLM / API key is supplied
# ---------------------------------------------------------------------------

def _offline_fallback_answer() -> str:
    """Compute the answer via direct tool calls so CI can run w/o an LLM."""

    ships = list_ship_names_for_cruise_line("TUI Cruises")
    capacities: List[int] = [
        get_ship_spec(ship, "berth_capacity")  # type: ignore[arg-type]
        for ship in ships
    ]

    if not ships or any(cap is None for cap in capacities):
        raise RuntimeError("Failed to fetch berth capacities from tools.")

    return str(sum(capacities) // len(capacities))


# ---------------------------------------------------------------------------
# Main CLI entry-point – can run either offline or through an LLM via smolagents
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(description="Answer the cruise-capacity question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain ONLY the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls")
    parser.add_argument(
        "--model_name",
        default="offline-fallback",
        help="Chat-model name (use 'offline-fallback' for deterministic local run)",
    )
    parser.add_argument("--api_key", default=None, help="Provider API key (if any)")
    parser.add_argument("--api_base", default=None, help="Custom base URL (if any)")
    args = parser.parse_args()

    # Read system prompt even if we go offline (keeps uniform file handling)
    system_prompt = Path(args.system_prompt_file).read_text()

    use_offline = args.model_name == "offline-fallback" or not args.api_key

    if use_offline:
        answer = _offline_fallback_answer()
        verbose_blob: Dict[str, Union[str, Any]] = {
            "mode": "offline_fallback",
            "reasoning": "Local deterministic execution without an LLM.",
            "answer": answer,
        }
    else:  # LLM path via smolagents
        try:
            from smolagents.models import OpenAIModel  # type: ignore
            from smolagents import ToolCallingAgent  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise ImportError(
                "smolagents is required for the LLM execution path. Install it or run with --model_name offline-fallback."
            ) from exc

        model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
        agent = ToolCallingAgent(
            tools=_SMOLAGENT_TOOLS,
            model=model,
            max_steps=10,
            verbosity_level=1,
            return_full_result=True,
        )

        full_result = agent.run(system_prompt)
        answer = str(full_result.output).strip()
        verbose_blob = {
            "mode": "llm",
            "messages": [
                (m.model_dump() if hasattr(m, "model_dump") else str(m)) for m in full_result.messages
            ],
            "answer": answer,
        }

    # Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, indent=2))


if __name__ == "__main__":
    main()
