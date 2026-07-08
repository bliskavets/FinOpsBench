import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ──────────────────────────────────────────────────────────────────────────────
# 3rd-party – smolagents
# ──────────────────────────────────────────────────────────────────────────────
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluator will have the package
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install with `pip install smolagents`."
    ) from exc

# ──────────────────────────────────────────────────────────────────────────────
# Domain-specific helpers (from our augmented toolbox)
# ──────────────────────────────────────────────────────────────────────────────
from tools_augmented import (  # noqa: E402 – imported after smolagents is ensured
    list_models_in_airline,
    get_manufacturer_for_model,
    get_spec_for_model,
    compute_average_capacity_for_models,
    list_models_by_manufacturer,
)

# ╭──────────────────────────────────────────────────────────────────────────╮
# │ Wrap helper functions as *tools* that the LLM can call.                 │
# ╰──────────────────────────────────────────────────────────────────────────╯


@_make_tool
def list_models_in_airline_tool(airline_name: str) -> List[str]:
    """Return aircraft model names that appear in the specified airline's fleet.

    Args:
        airline_name: The full name of the airline, e.g. "American Airlines".

    Returns:
        A list of aircraft model names (strings). Each model appears once even
        if multiple copies exist in the fleet.
    """
    return list_models_in_airline(airline_name)


@_make_tool
def get_manufacturer_for_model_tool(model_name: str) -> Optional[str]:
    """Return the manufacturer name for a given aircraft model.

    Args:
        model_name: Aircraft model name, e.g. "Airbus A321".

    Returns:
        The manufacturer's name (e.g. "Airbus", "Boeing") or ``None`` if the
        model is unknown.
    """
    return get_manufacturer_for_model(model_name)


@_make_tool
def get_spec_for_model_tool(model_name: str, spec_key: str) -> Optional[str]:
    """Retrieve an aircraft specification stored in the database.

    Args:
        model_name: Aircraft model name (e.g. "Airbus A321").
        spec_key: Name of the specification required. For this task, the key
            of interest is "avg_seating_capacity".

    Returns:
        The specification value as a string, or ``None`` if missing.
    """
    return get_spec_for_model(model_name, spec_key)


@_make_tool
def compute_average_capacity_for_models_tool(model_names: List[str]) -> Optional[int]:
    """Compute the average seating capacity across several aircraft models.

    Args:
        model_names: A list of aircraft model names whose *avg_seating_capacity*
            specs should be averaged.

    Returns:
        The arithmetic mean of the capacities (rounded to nearest integer) or
        ``None`` if capacities are unavailable.
    """
    return compute_average_capacity_for_models(model_names)


@_make_tool
def list_models_by_manufacturer_tool(manufacturer_name: str) -> List[str]:
    """List all aircraft models produced by a particular manufacturer.

    Primarily a decoy helper; not required for the optimal solution path.

    Args:
        manufacturer_name: Name of the manufacturer (e.g. "Airbus").

    Returns:
        A list of model names built by the manufacturer.
    """
    return list_models_by_manufacturer(manufacturer_name)


# ──────────────────────────────────────────────────────────────────────────────
# Deterministic fallback (useful for unit-tests)
# ──────────────────────────────────────────────────────────────────────────────

def _deterministic_solver() -> str:
    """By-pass the LLM and compute the answer directly (for tests)."""
    american_models = list_models_in_airline("American Airlines")
    airbus_models = [m for m in american_models if (get_manufacturer_for_model(m) or "").lower() == "airbus"]
    answer_int = compute_average_capacity_for_models(airbus_models)
    return str(answer_int)


# ──────────────────────────────────────────────────────────────────────────────
# Agent builder
# ──────────────────────────────────────────────────────────────────────────────

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *smolagents* ToolCallingAgent wired to our tools."""

    tools = [
        list_models_in_airline_tool,
        get_manufacturer_for_model_tool,
        get_spec_for_model_tool,
        compute_average_capacity_for_models_tool,
        list_models_by_manufacturer_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=15,
        return_full_result=True,
    )


# ──────────────────────────────────────────────────────────────────────────────
# Main CLI entry-point
# ──────────────────────────────────────────────────────────────────────────────

def main() -> None:  # noqa: D401
    """Run the agent on the supplied prompt and save both short & verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the airline-fleet QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's **final** answer")
    parser.add_argument("--output_verbose", required=True, help="File to write full JSON run trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env overrides)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  If MOCK_AGENT is set use deterministic solver (testing convenience)
    if os.environ.get("MOCK_AGENT", "0") == "1":
        final_answer = _deterministic_solver()
        verbose_payload = {
            "agent_mode": "deterministic_mock",
            "output": final_answer,
        }
    else:
        agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        # Convert messages to repr-string to avoid non-serialisable objects
        verbose_payload = {
            "output": final_answer,
            "messages": [str(m) for m in result.messages],
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
