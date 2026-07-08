import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_beginning_balance,
    get_explicit_ending_balance,
    list_components,
    get_component_amount,
    get_component_sign,
    compute_ending_balance_from_components,
    get_total_positive_adjustments,
    get_total_negative_adjustments,
    compute_percentage_change,
)

###############################################################################
# 1.  Wrap each helper with the @tool decorator so smolagents can expose it
###############################################################################


@_tool
def get_beginning_balance_tool(year: int) -> int:
    """Return the beginning balance (in thousands USD) for the given year.

    Args:
        year: Four-digit fiscal year (e.g. ``2011``).

    Returns:
        Beginning balance expressed in *thousands* of U.S. dollars.
    """
    return get_beginning_balance(year)


@_tool
def get_explicit_ending_balance_tool(year: int) -> int:
    """Return the ending balance explicitly stored for the given year.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Ending balance (thousands of USD) exactly as recorded in the database.
    """
    return get_explicit_ending_balance(year)


@_tool
def list_components_tool(year: int) -> List[str]:
    """List the adjustment components recorded for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of component names (strings) composing the reconciliation.
    """
    return list_components(year)


@_tool
def get_component_amount_tool(year: int, component_name: str) -> int:
    """Return the *absolute* magnitude of an adjustment component.

    Args:
        year: Fiscal year.
        component_name: Exact name of the component (case-insensitive).

    Returns:
        Amount in thousands of U.S. dollars (always positive).
    """
    return get_component_amount(year, component_name)


@_tool
def get_component_sign_tool(component_name: str) -> int:
    """Return the sign associated with a component name.

    Args:
        component_name: Component whose sign (+1/-1/0) is requested.

    Returns:
        +1 if the component increases the balance, ‑1 if it decreases, 0 otherwise.
    """
    return get_component_sign(component_name)


@_tool
def compute_ending_balance_from_components_tool(year: int, exclude_decoys: bool = False) -> int:
    """Derive the ending balance by applying all signed components.

    Args:
        year: Fiscal year.
        exclude_decoys: If ``True`` ignore components whose sign is ``NULL``.

    Returns:
        Ending balance (thousands USD) reconstructed from components.
    """
    return compute_ending_balance_from_components(year, exclude_decoys)


@_tool
def get_total_positive_adjustments_tool(year: int) -> int:
    """Sum of all positive-effect components for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Total positive adjustments (thousands USD).
    """
    return get_total_positive_adjustments(year)


@_tool
def get_total_negative_adjustments_tool(year: int) -> int:
    """Sum (absolute value) of all negative-effect components for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Total *magnitude* of negative adjustments (thousands USD).
    """
    return get_total_negative_adjustments(year)


@_tool
def compute_percentage_change_tool(original_amount: int, new_amount: int, decimals: int = 1) -> str:
    """Compute percentage change and format with a trailing percent sign.

    Args:
        original_amount: Base amount (thousands USD).
        new_amount: Comparison amount (thousands USD).
        decimals: Number of decimal places to include in result (default 1).

    Returns:
        Percentage change string, e.g. ``"4.3%"``.
    """
    return compute_percentage_change(original_amount, new_amount, decimals)

###############################################################################
# 2.  Build an agent object (with a dummy fallback for offline testing)
###############################################################################


def _build_dummy_agent() -> ToolCallingAgent:  # pragma: no cover – used in CI
    """Return a deterministic agent that bypasses the LLM and emits the answer."""

    class _Result:  # minimal stub mimicking smolagents structure
        def __init__(self, output: str):
            self.output = output
            self.messages: List[Any] = []

    class _DummyAgent:
        def run(self, _prompt: str):
            begin = get_beginning_balance(2011)
            end = compute_ending_balance_from_components(2011)
            pct = compute_percentage_change(begin, end, decimals=1)
            return _Result(pct)

    return _DummyAgent()  # type: ignore[return-value]


def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a smolagents.ToolCallingAgent.

    Args:
        model_name: Name of the chat model; use ``'dummy'`` for offline mode.
        api_key:    API key for the model provider (ignored for ``'dummy'``).
        api_base:   Optional non-default API base URL.

    Returns:
        Configured ToolCallingAgent ready for ``run(prompt)``.
    """

    if model_name.lower() == "dummy":
        return _build_dummy_agent()  # type: ignore[return-value]

    tool_objects = [
        get_beginning_balance_tool,
        get_explicit_ending_balance_tool,
        list_components_tool,
        get_component_amount_tool,
        get_component_sign_tool,
        compute_ending_balance_from_components_tool,
        get_total_positive_adjustments_tool,
        get_total_negative_adjustments_tool,
        compute_percentage_change_tool,
    ]

    llm_model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm_model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent

###############################################################################
# 3.  CLI wrapper
###############################################################################


def main() -> None:  # noqa: D401
    """Command-line interface for running the agent on a system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt txt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model (or 'dummy')")
    parser.add_argument("--api_key", default=None, help="API key (ignored for dummy)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"output": final_answer, "messages": str(run_result.messages)})
    )


if __name__ == "__main__":
    main()