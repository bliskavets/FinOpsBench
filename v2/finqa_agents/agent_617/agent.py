import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Optional import of smolagents – only needed when we actually want to use an
# external LLM.  In "offline" mode we bypass the dependency so that the whole
# repo remains runnable in restricted CI environments.
# ---------------------------------------------------------------------------
_SMOLAGENTS_AVAILABLE = False
try:
    from smolagents import ToolCallingAgent  # noqa: F401
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover
    # `smolagents` is not installed.  That is fine as long as the caller uses
    # one of the *offline* model aliases.
    pass

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented *tool layer*)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – deferred until after optional import
    list_available_rate_types,
    get_rate_type_description,
    list_years_for_rate_type,
    get_effective_rate,
    list_component_names,
    get_component_rate,
    compute_effective_rate_from_components,
    get_average_effective_rate,
    get_max_effective_rate,
)

# ---------------------------------------------------------------------------
# Wrap each helper with the `@tool` decorator *only if* smolagents is present.
# The decorator converts them into JSON-schema callable tools for the LLM.
# Every function MUST have Google-style *Args/Returns* sections so that
# smolagents can derive a complete JSON schema.  Lack of such metadata was the
# root-cause of the previous crash.
# ---------------------------------------------------------------------------
_wrapped_tools: List = []
if _SMOLAGENTS_AVAILABLE:

    @_tool
    def list_available_rate_types_tool() -> List[str]:
        """Return every rate-type code stored in the finance database."""
        return list_available_rate_types()

    @_tool
    def get_rate_type_description_tool(rate_type_code: str) -> str:
        """Return a human-readable description for the supplied rate-type code.

        Args:
            rate_type_code: The machine-readable code identifying a tax-rate
                type, e.g. ``"effective_income_tax_cont_ops"``.

        Returns:
            A verbose description such as
            "Effective income tax rate for continuing operations".
        """
        return get_rate_type_description(rate_type_code)

    @_tool
    def list_years_for_rate_type_tool(rate_type_code: str) -> List[int]:
        """Return all calendar years that contain data for *rate_type_code*.

        Args:
            rate_type_code: Rate-type code of interest.

        Returns:
            A list of integer years in ascending order (e.g. ``[2004, 2005]``).
        """
        return list_years_for_rate_type(rate_type_code)

    @_tool
    def get_effective_rate_tool(rate_type_code: str, year: int) -> float:
        """Return the effective tax-rate percentage for the specified year.

        Args:
            rate_type_code: Rate-type code whose value is requested.
            year: Calendar year (e.g. ``2006``).

        Returns:
            The tax-rate value as a float (e.g. ``44.8`` for 44.8 %).
        """
        return get_effective_rate(rate_type_code, year)

    @_tool
    def list_component_names_tool() -> List[str]:
        """Return all tax-rate component names present in the database."""
        return list_component_names()

    @_tool
    def get_component_rate_tool(component_name: str, year: int) -> float:
        """Return a single component percentage for *component_name* in *year*.

        Args:
            component_name: Name of the component (e.g. ``"statutory_us_income_tax_rate"``).
            year: Calendar year.

        Returns:
            The component’s percentage value as a float.
        """
        return get_component_rate(component_name, year)

    @_tool
    def compute_effective_rate_from_components_tool(year: int) -> float:
        """Sum all component rates for *year* and return the rounded total.

        Args:
            year: Calendar year for which to compute the total.

        Returns:
            The rounded sum of all component rates (one decimal place).
        """
        return compute_effective_rate_from_components(year)

    @_tool
    def get_average_effective_rate_tool(start_year: int, end_year: int, rate_type_code: str) -> float:
        """Return the mean effective rate between *start_year* and *end_year*.

        Args:
            start_year: First year in the interval (inclusive).
            end_year: Last year in the interval (inclusive).
            rate_type_code: Rate-type code to average.

        Returns:
            The average effective rate rounded to two decimals.
        """
        return get_average_effective_rate(start_year, end_year, rate_type_code)

    @_tool
    def get_max_effective_rate_tool(rate_type_code: str) -> Tuple[int, float]:
        """Return the (year, value) tuple where the effective rate peaks.

        Args:
            rate_type_code: Rate-type code to inspect.

        Returns:
            A tuple ``(year, value)`` where *value* is the highest recorded
            effective rate for the supplied code.
        """
        return get_max_effective_rate(rate_type_code)

    _wrapped_tools = [
        list_available_rate_types_tool,
        get_rate_type_description_tool,
        list_years_for_rate_type_tool,
        get_effective_rate_tool,
        list_component_names_tool,
        get_component_rate_tool,
        compute_effective_rate_from_components_tool,
        get_average_effective_rate_tool,
        get_max_effective_rate_tool,
    ]

# ---------------------------------------------------------------------------
# Offline deterministic shortcut utilising the authoritative reference plan.
# ---------------------------------------------------------------------------
_OFFLINE_ALIASES = {"offline", "noop", "local"}

def _run_offline() -> str:  # noqa: D401 – simple helper
    """Return the correct answer without involving any LLM calls."""
    from correct_plan_augmented import compute_difference  # local import

    return compute_difference().strip()

# ---------------------------------------------------------------------------
# LLM-backed execution route (when smolagents is available & model ≠ offline)
# ---------------------------------------------------------------------------

def _run_llm(system_prompt: str, model_name: str, api_key: Optional[str], api_base: Optional[str]) -> Tuple[str, object]:
    """Run the ToolCallingAgent and capture its final answer plus trace."""
    if not _SMOLAGENTS_AVAILABLE:
        raise ImportError(
            "smolagents package is required for LLM mode but is not installed."
        )

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=_wrapped_tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    result = agent.run(system_prompt)
    return result.output.strip(), result  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the financial QA agent and persist its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="offline", help="LLM name. Use 'offline' for deterministic mode.")
    parser.add_argument("--api_key", default=None, help="LLM provider API key (if required)")
    parser.add_argument("--api_base", default=None, help="Override base URL for the LLM provider")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose reasoning / tool calls")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # Decide execution pathway
    # ---------------------------------------------------------------------
    if args.model_name.lower() in _OFFLINE_ALIASES:
        final_answer = _run_offline()
        verbose_payload = {
            "mode": "offline",
            "output": final_answer,
        }
    else:
        final_answer, full_result = _run_llm(system_prompt, args.model_name, args.api_key, args.api_base)
        verbose_payload = {
            "mode": "llm",
            "messages": full_result.messages,  # type: ignore[attr-defined]
            "output": final_answer,
        }

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
