import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions exposed as TOOLS
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_unit_types,
    get_unit_class_id,
    list_redemption_event_ids,
    get_redemption_event_details,
    # Distractors – included to offer a wider action space
    get_par_value_per_unit,
    get_average_redeemed_par_value,
)

###############################################################################
# Wrap each low-level Python callable as a smolagents.Tool with a fully-
# specified docstring so that JSON schema generation works without errors.
###############################################################################


@make_tool
def list_unit_types_tool() -> List[str]:
    """Return the alphabetically-sorted list of *unit types* present.

    Returns:
        List[str]: Every unit_type value contained in the database, sorted
        A→Z.  Example: ["class a preferred units", "preferred a units", ...]
    """
    return list_unit_types()


@make_tool
def get_unit_class_id_tool(unit_type: str) -> Optional[int]:
    """Translate a *unit_type* label into its internal primary-key id.

    Args:
        unit_type (str): Human-readable unit type – case insensitive.

    Returns:
        Optional[int]: Integer id if the unit type exists, otherwise ``None``.
    """
    return get_unit_class_id(unit_type)


@make_tool
def list_redemption_event_ids_tool(
    unit_class_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[int]:
    """List redemption-event identifiers for the specified unit class.

    Args:
        unit_class_id (int): Primary-key id for the desired unit class.
        start_date (str, optional): ISO date ``YYYY-MM-DD`` (inclusive) that
            limits results to events occurring *on/after* this date.
        end_date (str, optional): ISO date ``YYYY-MM-DD`` (inclusive) that
            limits results to events occurring *on/before* this date.

    Returns:
        List[int]: Redemption-event ids matching the filters, ordered by date.
    """
    return list_redemption_event_ids(unit_class_id, start_date=start_date, end_date=end_date)


@make_tool
def get_redemption_event_details_tool(event_id: int) -> Dict[str, Any]:
    """Fetch details for a single redemption event.

    Args:
        event_id (int): Primary-key id of the redemption_event row.

    Returns:
        Dict[str, Any]: Dictionary with keys
            ``unit_class_id``, ``redemption_date``, ``units_redeemed``,
            ``par_value_redeemed_millions``, and ``redemption_method``.
    """
    return get_redemption_event_details(event_id)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not needed for the optimal solution
# ---------------------------------------------------------------------------


@make_tool
def get_par_value_per_unit_tool(unit_type: str) -> Optional[float]:
    """Return the par value per single unit (in USD thousands).

    Args:
        unit_type (str): Human-readable unit type label.

    Returns:
        Optional[float]: Par value per unit (thousands USD) or ``None`` if the
        unit type does not exist.
    """
    return get_par_value_per_unit(unit_type)


@make_tool
def get_average_redeemed_par_value_tool(category: str) -> Optional[float]:
    """Compute the average *par value redeemed* (in millions) for a category.

    Args:
        category (str): Unit class category (e.g., "preferred"). Case
            insensitive.

    Returns:
        Optional[float]: Average par value in millions, or ``None`` if no
        matching events exist.
    """
    return get_average_redeemed_par_value(category)


# ---------------------------------------------------------------------------
# Helper – construct the agent wired with our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent pre-loaded with all tools."""

    tool_objects: List[Tool] = [
        list_unit_types_tool,
        get_unit_class_id_tool,
        list_redemption_event_ids_tool,
        get_redemption_event_details_tool,
        get_par_value_per_unit_tool,
        get_average_redeemed_par_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple runner
    """Run the tool-calling agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Execute the Kimco QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path to write the agent's reasoning JSON")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": result.output,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
