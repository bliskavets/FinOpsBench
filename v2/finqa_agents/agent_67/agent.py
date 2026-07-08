import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – expected in eval image
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with\n            `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level logic implemented earlier (tools_augmented.py)
# ---------------------------------------------------------------------------
import tools_augmented as _t

###############################################################################
# Tool wrappers
###############################################################################
# The @tool decorator introspects a function’s *docstring* in order to build a
# JSON schema for function-calling models.  The docstring therefore **must**
# include a description for *every* argument in an "Args:" section.
###############################################################################


@_tool
def list_obligation_types() -> List[str]:
    """Return all contractual-obligation names stored in the database."""

    return _t.list_obligation_types()


@_tool
def get_obligation_id(obligation_name: str) -> Optional[int]:
    """Translate a human-readable obligation name to its internal identifier.

    Args:
        obligation_name (str): The descriptive label (e.g. "operating leases").

    Returns:
        Optional[int]: Surrogate key used inside the database, or ``None`` if
            the name is not recognised.
    """

    return _t.get_obligation_id(obligation_name)


@_tool
def list_period_codes() -> List[str]:
    """Retrieve canonical time-bucket codes (e.g. "less_than_1_year")."""

    return _t.list_period_codes()


@_tool
def get_payment_amount(obligation_id: int, period_code: str) -> Optional[int]:
    """Fetch the monetary amount scheduled for an obligation / time bucket.

    Args:
        obligation_id (int): Internal id obtained from ``get_obligation_id``.
        period_code (str): One of the values returned by ``list_period_codes``.

    Returns:
        Optional[int]: Amount in *thousands* of USD, or ``None`` if no record
            exists for the specified parameters.
    """

    return _t.get_payment_amount(obligation_id, period_code)


@_tool
def compute_sum(values: List[int]) -> int:
    """Return the arithmetic **sum** of a list of integers.

    Args:
        values (List[int]): Sequence of integers to add together.

    Returns:
        int: The numerical sum of all items in *values*.
    """

    return _t.compute_sum(values)


@_tool
def compute_percentage(numerator: int, denominator: int, round_to: int = 0) -> str:
    """Compute ``numerator / denominator`` as a percentage string.

    Args:
        numerator (int): The part value.
        denominator (int): The whole value with which *numerator* is compared.
        round_to (int, optional): Decimal places to round to (default 0).

    Returns:
        str: Percentage formatted with a trailing percent sign (e.g. "14%").
    """

    return _t.compute_percentage(numerator, denominator, round_to)


@_tool
def get_facility_locations(country: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve information about facilities (provided as a decoy).

    Args:
        country (str, optional): If provided, filter results by country name.

    Returns:
        List[Dict[str, Any]]: Each item contains ``facility_name``, ``country``
            and ``square_feet`` fields.
    """

    return _t.get_facility_locations(country)

###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to the tools.

    Args:
        model_name (str): Chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (str | None): API key for the OpenAI-compatible backend.
        api_base (str | None): Optional override for the HTTP base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tool_pool = [
        list_obligation_types,
        get_obligation_id,
        list_period_codes,
        get_payment_amount,
        compute_sum,
        compute_percentage,
        get_facility_locations,  # decoy – adds noise to the tool surface
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_pool,
        model=model,
        max_steps=10,
        verbosity_level=1,  # keep console noise minimal for eval
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################


def main() -> None:  # noqa: D401 – simple runner
    """Run the agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the contractual-obligation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (OpenAI API id)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional override)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & execute
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results – final answer & full reasoning trace
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [str(msg) for msg in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
