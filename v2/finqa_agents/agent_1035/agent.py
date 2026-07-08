import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – installed in eval environment
    raise ImportError(
        "The 'smolagents' package must be installed to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reorganizations,
    get_reorganization_id,
    list_components_for_reorg,
    get_component_amount,
    get_total_purchase_consideration,
    list_financial_instruments_for_reorg,
    get_equity_instruments,
    get_average_component_amount,
    get_component_count,
)

# ---------------------------------------------------------------------------
# Wrap the helpers with the `@make_tool` decorator so the LLM can call them.
# Each docstring MUST follow the Google-style "Args: … Returns: …" format that
# smolagents expects when auto-generating the JSON schema.
# ---------------------------------------------------------------------------


@make_tool
def list_reorganizations_tool() -> List[str]:
    """Return the names of all reorganizations in the dataset.

    Returns:
        List[str]: Alphabetically-sorted list containing every reorganization
            name stored in the database.
    """
    return list_reorganizations()


@make_tool
def get_reorganization_id_tool(reorg_name: str) -> Optional[int]:
    """Look up the internal identifier for a given reorganization.

    Args:
        reorg_name (str): The **exact** reorganization name (case-insensitive).

    Returns:
        Optional[int]: Integer primary-key ID if the reorganization exists,
            otherwise *None*.
    """
    return get_reorganization_id(reorg_name)


@make_tool
def list_components_for_reorg_tool(reorg_id: int) -> List[str]:
    """List the individual purchase-consideration components of a reorganization.

    Args:
        reorg_id (int): Primary-key identifier of the target reorganization.

    Returns:
        List[str]: Component names sorted alphabetically.
    """
    return list_components_for_reorg(reorg_id)


@make_tool
def get_component_amount_tool(reorg_id: int, component_name: str) -> Optional[float]:
    """Retrieve the monetary amount for a single component.

    Args:
        reorg_id (int): Identifier of the reorganization that contains the
            component.
        component_name (str): Display name of the component
            (case-insensitive match).

    Returns:
        Optional[float]: Amount in **millions** of USD if found, otherwise
            *None*.
    """
    return get_component_amount(reorg_id, component_name)


@make_tool
def get_total_purchase_consideration_tool(reorg_id: int) -> float:
    """Return the *total* purchase consideration for a reorganization.

    Args:
        reorg_id (int): Primary-key identifier of the reorganization.

    Returns:
        float: Total purchase consideration expressed in millions of USD.
    """
    return get_total_purchase_consideration(reorg_id)


# ---------------------------- Optional / exploratory tools ----------------------------


@make_tool
def list_financial_instruments_for_reorg_tool(reorg_id: int) -> List[Dict[str, Any]]:
    """List all financial instruments linked to a reorganization.

    Args:
        reorg_id (int): Target reorganization identifier.

    Returns:
        List[Dict[str, Any]]: Each dict includes the keys
            ``instrument_name``, ``instrument_type`` and ``component_name``.
    """
    return list_financial_instruments_for_reorg(reorg_id)


@make_tool
def get_equity_instruments_tool(reorg_id: int) -> List[str]:
    """Return equity-type instruments for a reorganization.

    Args:
        reorg_id (int): Identifier of the reorganization.

    Returns:
        List[str]: Names of instruments whose type equals "equity".
    """
    return get_equity_instruments(reorg_id)


@make_tool
def get_average_component_amount_tool(reorg_id: int) -> float:
    """Compute the arithmetic average component amount for a reorganization.

    Args:
        reorg_id (int): Target reorganization identifier.

    Returns:
        float: Average amount in millions of USD.
    """
    return get_average_component_amount(reorg_id)


@make_tool
def get_component_count_tool(reorg_id: int) -> int:
    """Count how many components comprise the purchase consideration.

    Args:
        reorg_id (int): Reorganization identifier.

    Returns:
        int: Number of distinct components.
    """
    return get_component_count(reorg_id)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired with our finance-domain tools.

    Args:
        model_name (str): Chat-model identifier (e.g. ``gpt-3.5-turbo-0613``).
        api_key (Optional[str]): API key for the model provider, if required.
        api_base (Optional[str]): Alternative base URL for the model endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready to run with a system prompt.
    """

    tools: List[Tool] = [
        list_reorganizations_tool,
        get_reorganization_id_tool,
        list_components_for_reorg_tool,
        get_component_amount_tool,
        get_total_purchase_consideration_tool,
        list_financial_instruments_for_reorg_tool,
        get_equity_instruments_tool,
        get_average_component_amount_tool,
        get_component_count_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent with the supplied system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the Visa purchase-consideration QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate model base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = agent_result.output.strip()
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()