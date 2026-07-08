import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation runner installs smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with:\n    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific (augmented) tool functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_acquisitions,
    get_acquisition_id_by_target,
    list_components_for_acquisition,
    get_component_id_by_name,
    get_component_amount_for_acquisition,
    get_estimated_purchase_price_for_acquisition,
    list_global_components,
    get_latest_acquisition_total_purchase_price,
)

# ---------------------------------------------------------------------------
# Wrap low-level callables with the @tool decorator so that the LLM can call
# them via the JSON-function-calling interface.  smolagents is strict about
# docstring formatting – every parameter appearing in the signature *must* be
# documented inside an "Args:" (or "Parameters") section.
# ---------------------------------------------------------------------------


@_tool
def list_all_acquisitions_tool() -> List[list]:
    """Return every acquisition held in the synthetic database.

    Returns:
        List[list]: Each inner list contains ``[id, target_name, acquisition_date]``.
    """
    # tuples are converted to lists so they are JSON-serialisable out-of-the-box
    return list_all_acquisitions()


@_tool
def get_acquisition_id_by_target_tool(target_name: str) -> Optional[int]:
    """Look up an acquisition's primary-key id via its *target name*.

    Args:
        target_name (str): The name of the acquisition target (case-insensitive),
            e.g. "R2 Technology".

    Returns:
        Optional[int]: The acquisition id if found; ``None`` otherwise.
    """
    return get_acquisition_id_by_target(target_name)


@_tool
def list_components_for_acquisition_tool(acquisition_id: int) -> List[list]:
    """List all purchase-price allocation components for a given acquisition.

    Args:
        acquisition_id (int): The numeric id of the acquisition obtained from
            ``list_all_acquisitions`` or ``get_acquisition_id_by_target``.

    Returns:
        List[list]: Each inner list is ``[component_name, amount_thousands]``.
    """
    return list_components_for_acquisition(acquisition_id)


@_tool
def get_component_id_by_name_tool(component_name: str) -> Optional[int]:
    """Retrieve the global component id for a component description.

    Args:
        component_name (str): Component description such as "goodwill".

    Returns:
        Optional[int]: Component id if found; ``None`` if the name is unknown.
    """
    return get_component_id_by_name(component_name)


@_tool
def get_component_amount_for_acquisition_tool(acquisition_id: int, component_id: int) -> int:
    """Return the amount (in thousands of USD) allocated to a component.

    Args:
        acquisition_id (int): The id of the acquisition of interest.
        component_id (int): The id that uniquely identifies the component
            (from ``get_component_id_by_name``).

    Returns:
        int: Amount allocated to the component in **thousands of dollars**. If
        no such mapping exists, the function returns 0.
    """
    return get_component_amount_for_acquisition(acquisition_id, component_id)


@_tool
def get_estimated_purchase_price_for_acquisition_tool(acquisition_id: int) -> int:
    """Return the *total* estimated purchase price for an acquisition.

    Args:
        acquisition_id (int): The numeric id of the acquisition.

    Returns:
        int: Estimated purchase price in **thousands of dollars**. If the
        acquisition is unknown the function returns 0.
    """
    return get_estimated_purchase_price_for_acquisition(acquisition_id)


# ---------------------------- supplementary tools ---------------------------


@_tool
def list_global_components_tool() -> List[str]:
    """Return the master list of component names defined in the system.

    Returns:
        List[str]: Sorted list of unique component descriptions (e.g. "goodwill").
    """
    return list_global_components()


@_tool
def get_latest_acquisition_total_purchase_price_tool() -> int:
    """Return the purchase price for the chronologically most-recent deal.

    This is a *decoy* utility that is not required for the optimal plan but
    adds realism and potential distraction for the agent.

    Returns:
        int: Purchase price (in thousands of USD) for the latest acquisition by
        date, or 0 if no acquisitions exist.
    """
    return get_latest_acquisition_total_purchase_price()


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent wired up to our tool set
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a smolagents ``ToolCallingAgent`` with all of our financial tools.

    Args:
        model_name (str): OpenAI chat-model identifier (e.g. ``gpt-3.5-turbo-0613``).
        api_key (Optional[str]): OpenAI API key.  The evaluation harness will
            supply this when needed.
        api_base (Optional[str]): Custom OpenAI-compatible endpoint (optional).

    Returns:
        ToolCallingAgent: The ready-to-run agent instance.
    """
    tool_registry = [
        list_all_acquisitions_tool,
        get_acquisition_id_by_target_tool,
        list_components_for_acquisition_tool,
        get_component_id_by_name_tool,
        get_component_amount_for_acquisition_tool,
        get_estimated_purchase_price_for_acquisition_tool,
        # extras
        list_global_components_tool,
        get_latest_acquisition_total_purchase_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main() -> None:  # noqa: D401
    """Run the LLM-powered agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Execute the tool-aware financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's short answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full reasoning / tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist the concise answer and the verbose run-metadata
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
