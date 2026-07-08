import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependencies (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – eval environment supplies smolagents
    raise ImportError(
        "The 'smolagents' Python package is required to run agent.py. "
        "Install it with `pip install smolagents` before executing."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_ci_aliases,
    get_component_id_from_alias,
    get_balance_by_component_id,
    calculate_net_change,
    list_financial_metrics,
)

###############################################################################
#                           Tool wrappers                                     #
# ---------------------------------------------------------------------------
# Each helper from tools_augmented.py is wrapped with the @tool decorator so
# that smolagents can call it dynamically.  All docstrings follow the Google
# style that smolagents can parse into JSON-schema definitions.
###############################################################################


@_make_tool
def list_all_ci_aliases_tool() -> List[str]:
    """Return the complete set of component aliases in the database."""

    return list_all_ci_aliases()


@_make_tool
def get_component_id_from_alias_tool(alias: str) -> int:  # noqa: D401
    """Translate a human-friendly alias into its numeric ``component_id``.

    Args:
        alias: The alias to resolve, e.g. ``"other_uci"``.

    Returns:
        The integer ``component_id`` corresponding to the alias.
    """

    return get_component_id_from_alias(alias)


@_make_tool
def get_balance_by_component_id_tool(component_id: int, year: int) -> int:  # noqa: D401
    """Return the year-end balance (in USD millions) for a component/year pair.

    Args:
        component_id: Numeric id from ``ci_components``.
        year: Fiscal year for which the balance is requested (e.g. 2001).

    Returns:
        Balance as an integer in millions of USD.
    """

    return get_balance_by_component_id(component_id, year)


@_make_tool
def calculate_net_change_tool(later_amount: int, earlier_amount: int) -> int:  # noqa: D401
    """Compute ``later_amount − earlier_amount``.

    Args:
        later_amount: Numeric balance for the later year.
        earlier_amount: Numeric balance for the earlier year.

    Returns:
        The arithmetic difference between the two amounts.
    """

    return calculate_net_change(later_amount, earlier_amount)


# Red-herring exploratory tool -------------------------------------------------
@_make_tool
def list_financial_metrics_tool(year: int) -> Dict[str, float]:  # noqa: D401
    """Return assorted financial ratios for the provided fiscal year.

    This information is *not* needed to solve the main task, but it is
    available to the agent as additional context and to increase the search
    space.

    Args:
        year: The fiscal year for which metrics should be returned (e.g. 2001).

    Returns:
        A mapping from metric names to their values for the specified year.
    """

    return list_financial_metrics(year)


###############################################################################
#                       Build the ToolCallingAgent                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents ``ToolCallingAgent`` wired to tools."""

    tool_objects = [
        list_all_ci_aliases_tool,
        get_component_id_from_alias_tool,
        get_balance_by_component_id_tool,
        calculate_net_change_tool,
        list_financial_metrics_tool,  # distractor
    ]

    llm_model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm_model,
        max_steps=12,        # plenty for chain-of-thought + 4-hop solution
        verbosity_level=20,  # capture intermediate reasoning for debugging
        return_full_result=True,
    )
    return agent


###############################################################################
#                              CLI wrapper                                   #
###############################################################################

def main() -> None:  # noqa: D401 – script entry-point
    """Run the agent with the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the State-Street OCI agent.")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the text file containing the system prompt.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the agent's final plain-text answer will be written.",
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-usage trace.",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat model name to pass through to OpenAIModel.",
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")

    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Create & invoke agent
    # ---------------------------------------------------------------------
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Capture both the answer and the full messages/history in JSON so that
    # graders can analyse tool usage.
    verbose_payload: Dict[str, Any] = {
        "output": agent_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
