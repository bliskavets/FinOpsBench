import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – provided by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – installed by the grader
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – these are the *real* helper functions an LLM may call
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_for_acquirer,
    get_acquisition_id_by_target,
    get_total_estimated_purchase_price,
    list_allocation_components,
    get_component_amount,
    compute_goodwill_percentage,
    get_average_goodwill_ratio_for_acquirer,
)

###############################################################################
# Wrap each low-level Python helper as a smolagents *Tool*                   #
###############################################################################


@_make_tool
def list_acquisitions_for_acquirer_tool(acquirer_name: str) -> List[Dict[str, Any]]:
    """Return basic information on every acquisition carried out by an *acquirer*.

    Args:
        acquirer_name (str): Corporate name of the acquiring company (e.g. "Hologic").

    Returns:
        List[Dict[str, Any]]: Each element is a dictionary with keys ``id``,
        ``target_company`` and ``acquisition_date`` (ISO-8601 string).
    """
    return list_acquisitions_for_acquirer(acquirer_name)


@_make_tool
def get_acquisition_id_by_target_tool(target_company: str) -> int:
    """Return the primary-key *id* of the acquisition whose target matches *target_company*.

    Args:
        target_company (str): Name of the target company (case-insensitive).

    Returns:
        int: Numerical identifier of the acquisition record.
    """
    return get_acquisition_id_by_target(target_company)


@_make_tool
def get_total_estimated_purchase_price_tool(acquisition_id: int) -> float:
    """Return the total estimated purchase price for the given *acquisition_id*.

    Args:
        acquisition_id (int): Primary-key identifier of the acquisition.

    Returns:
        float: Total estimated purchase price (units: *thousands* of currency).
    """
    return get_total_estimated_purchase_price(acquisition_id)


@_make_tool
def list_allocation_components_tool(acquisition_id: int) -> List[str]:
    """List the component names within the purchase-price allocation for an acquisition.

    Args:
        acquisition_id (int): Primary-key identifier of the acquisition.

    Returns:
        List[str]: Alphabetically sorted component names.
    """
    return list_allocation_components(acquisition_id)


@_make_tool
def get_component_amount_tool(acquisition_id: int, component_name: str) -> float:
    """Return the amount linked to *component_name* inside an acquisition's allocation.

    Args:
        acquisition_id (int): Primary-key identifier of the acquisition.
        component_name (str): Name of the component (e.g. "Goodwill").

    Returns:
        float: Amount attributed to the component (units: *thousands* of currency).
    """
    return get_component_amount(acquisition_id, component_name)


# Convenience / potential shortcut tools ------------------------------------


@_make_tool
def compute_goodwill_percentage_tool(acquisition_id: int) -> float:
    """Directly compute (goodwill ÷ total purchase price) × 100 for *acquisition_id*.

    Args:
        acquisition_id (int): Primary-key identifier of the acquisition.

    Returns:
        float: Percentage of the purchase price allocated to goodwill.
    """
    return compute_goodwill_percentage(acquisition_id)


@_make_tool
def get_average_goodwill_ratio_for_acquirer_tool(acquirer_name: str) -> float:
    """Return the mean goodwill percentage across *all* acquisitions of *acquirer_name*.

    Args:
        acquirer_name (str): Corporate name of the acquiring company.

    Returns:
        float: Average goodwill percentage (in % units).
    """
    return get_average_goodwill_ratio_for_acquirer(acquirer_name)


###############################################################################
# Helper – assemble a ToolCallingAgent tied to the above tools               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a smolagents *ToolCallingAgent* wired to all tools.

    Args:
        model_name (str, optional): OpenAI chat-model ID. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (str, optional): OpenAI API key. Can also be supplied via ENV var.
        api_base (str, optional): Alternative OpenAI-compatible endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready to ``run(prompt)``.
    """

    tool_objs: List[Tool] = [
        list_acquisitions_for_acquirer_tool,
        get_acquisition_id_by_target_tool,
        get_total_estimated_purchase_price_tool,
        list_allocation_components_tool,
        get_component_amount_tool,
        compute_goodwill_percentage_tool,
        get_average_goodwill_ratio_for_acquirer_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry point                                                            #
###############################################################################


def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-analytics agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's concise answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning trace and tool calls.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible API base.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": agent_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")

    # Also echo to stdout for quick inspection
    print(agent_result.output.strip())


if __name__ == "__main__":
    main()
