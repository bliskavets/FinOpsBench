import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: "smolagents"
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via 'pip install smolagents'."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_lease_type_id,
    get_year_label_id,
    get_lease_payment_amount,
    compute_percentage,
    list_all_year_labels_for_lease_type,
    list_asset_categories,
    get_random_asset_description,
)

###############################################################################
# Wrap the plain Python helpers into *smolagents* Tool objects.
# Every argument must be documented in the docstring so that smolagents can
# auto-generate a JSON schema for function-calling models.
###############################################################################


@_make_tool
def get_lease_type_id_tool(lease_type_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a given lease-type.

    Args:
        lease_type_name: Human-readable lease type such as "operating" or
            "capital".

    Returns:
        Integer primary-key id representing the requested lease type inside the
        database.
    """
    return get_lease_type_id(lease_type_name)


@_make_tool
def get_year_label_id_tool(label: str) -> int:  # noqa: D401
    """Translate a year label into its internal identifier.

    Args:
        label: Year label appearing in the disclosure schedule (e.g., "2010",
            "later years", "total minimum lease payments").

    Returns:
        Integer id of the year-label record.
    """
    return get_year_label_id(label)


@_make_tool
def get_lease_payment_amount_tool(lease_type_id: int, year_label_id: int) -> int:  # noqa: D401
    """Return the scheduled payment amount for a lease-type / year combo.

    Args:
        lease_type_id: Numeric id retrieved via *get_lease_type_id_tool*.
        year_label_id: Numeric id retrieved via *get_year_label_id_tool*.

    Returns:
        Payment amount expressed in *millions* of USD.
    """
    return get_lease_payment_amount(lease_type_id, year_label_id)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:  # noqa: D401,E501
    """Compute *numerator / denominator* as a percentage string.

    Args:
        numerator: The value constituting 100 % when divided by *denominator*.
        denominator: The reference value.
        decimals: Number of decimal places for the formatted percentage.

    Returns:
        Formatted percentage such as "10.8%".
    """
    return compute_percentage(numerator, denominator, decimals)


@_make_tool
def list_all_year_labels_for_lease_type_tool(lease_type_id: int) -> List[Tuple[str, int]]:  # noqa: D401,E501
    """List every (year-label, amount) pair for a given lease type.

    Args:
        lease_type_id: Numeric id representing the lease type.

    Returns:
        A list of tuples where each tuple contains (label, amount_millions).
    """
    return list_all_year_labels_for_lease_type(lease_type_id)


# ------------------------------ Distraction tools ---------------------------


@_make_tool
def list_asset_categories_tool() -> List[str]:  # noqa: D401
    """Return the names of all asset categories (irrelevant to the task)."""
    return list_asset_categories()


@_make_tool
def get_random_asset_description_tool(category_name: str) -> Optional[str]:  # noqa: D401,E501
    """Return a random asset description within the selected category.

    Args:
        category_name: Name of the asset category (e.g., "locomotives").

    Returns:
        Description string for a randomly chosen asset or *None* if the
        category has no assets.
    """
    return get_random_asset_description(category_name)


###############################################################################
# Helper to build a ToolCallingAgent wired up with the above tool objects.
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401,E501
    """Instantiate and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model, e.g. "gpt-3.5-turbo-0613".
        api_key: API key for the model provider (OpenAI key for OpenAI models).
        api_base: Optional alternate base URL for API requests.

    Returns:
        A ready-to-use ToolCallingAgent instance.
    """
    tool_objects = [
        get_lease_type_id_tool,
        get_year_label_id_tool,
        get_lease_payment_amount_tool,
        compute_percentage_tool,
        list_all_year_labels_for_lease_type_tool,
        # distraction tools
        list_asset_categories_tool,
        get_random_asset_description_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and write the outputs."""

    parser = argparse.ArgumentParser(description="Run the lease-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent interaction")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI backend")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env override if omitted)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer = agent_result.output.strip()

    # 3️⃣  Persist the outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
