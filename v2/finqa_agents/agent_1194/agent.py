import argparse
import json
from pathlib import Path
from typing import List, Any, Optional

# ---------------------------------------------------------------------------
# 1.  External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool  # decorator that exposes fn as JSON-schema tool
except ImportError as exc:  # pragma: no cover – the evaluation environment *must* have smolagents
    raise ImportError(
        "The 'smolagents' package is required for `agent.py` but is not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# 2.  Import the **domain-specific** logic that actually touches the database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_grant_types,
    get_grant_type_id,
    get_fiscal_year_id,
    fetch_grant_fair_value,
    calculate_percentage_change,
    # Distractor tools (not needed for the optimal path but deliberately exposed)
    get_expected_volatility,
    get_risk_free_rate,
)

###############################################################################
# 3.  Tool-wrapper layer – the decorator inspects signature & docstring
###############################################################################


@_tool
def list_available_grant_types_tool() -> List[str]:
    """Return all grant-type codes that exist in the synthetic database."""
    return list_available_grant_types()


@_tool
def get_grant_type_id_tool(grant_code: str) -> int:
    """Translate a *grant_code* such as "PSU" to its internal identifier.

    Args:
        grant_code: Short code of the grant type (e.g. "PSU").

    Returns:
        Integer primary-key for the specified grant type.
    """
    return get_grant_type_id(grant_code)


@_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the internal fiscal-year ID for *year* (e.g. 2018).

    Args:
        year: Calendar year.

    Returns:
        Surrogate key from the ``fiscal_years`` table.
    """
    return get_fiscal_year_id(year)


@_tool
def fetch_grant_fair_value_tool(fiscal_year_id: int, grant_type_id: int) -> float:
    """Fetch the grant-date fair value for a given fiscal-year / grant-type pair.

    Args:
        fiscal_year_id: Result from ``get_fiscal_year_id_tool``.
        grant_type_id:  Result from ``get_grant_type_id_tool``.

    Returns:
        Fair value per share (USD).
    """
    return fetch_grant_fair_value(fiscal_year_id, grant_type_id)


@_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Calculate the percentage change from *old_value* to *new_value*.

    Args:
        new_value: Later (more recent) numeric value.
        old_value: Earlier (baseline) numeric value.

    Returns:
        Percentage change, where positive means an increase.
    """
    return calculate_percentage_change(new_value, old_value)


# ------------------------ Distractor / supplementary tools ------------------

@_tool
def get_expected_volatility_tool(year: int) -> float:
    """Return the expected stock-price volatility assumption for *year*.

    Args:
        year: Calendar year whose volatility assumption is requested.

    Returns:
        Expected volatility expressed as a percentage (e.g. 17.2).
    """
    return get_expected_volatility(year)


@_tool
def get_risk_free_rate_tool(year: int) -> float:
    """Return the risk-free interest-rate assumption for *year*.

    Args:
        year: Calendar year whose risk-free rate assumption is requested.

    Returns:
        Risk-free rate expressed as a percentage (e.g. 2.36).
    """
    return get_risk_free_rate(year)

###############################################################################
# 4.  Helper – build the *ToolCallingAgent*
###############################################################################


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a ``ToolCallingAgent`` wired to our wrapper tools.

    Args:
        model_name: Name/ID of the chat model.
        api_key:    API key for the provider.
        api_base:   Optional custom base URL.

    Returns:
        Configured ``ToolCallingAgent`` ready for execution.
    """

    tool_objects: List[Tool] = [
        list_available_grant_types_tool,
        get_grant_type_id_tool,
        get_fiscal_year_id_tool,
        fetch_grant_fair_value_tool,
        calculate_percentage_change_tool,
        # Distractors
        get_expected_volatility_tool,
        get_risk_free_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # include reasoning & tool calls in verbose output
        return_full_result=True,
    )
    return agent

###############################################################################
# 5.  CLI entry-point
###############################################################################


def main() -> None:  # noqa: D401 – simple script
    """Run the agent on the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model provider")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [
            (m.model_dump() if hasattr(m, "model_dump") else str(m)) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
