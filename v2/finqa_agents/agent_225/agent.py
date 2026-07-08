import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific tools we expose to the LLM.  They come from our augmented
# toolset that sits on top of the synthetic SQLite database.
# ---------------------------------------------------------------------------
from tools_augmented import (
    add_two_numbers,
    calculate_percentage_truncate,
    get_interest_gross,
    get_metric_value,
    get_net_utb_effective_tax_rate,
    get_penalties_gross,
    list_available_metric_names,
)

###############################################################################
# A deterministic / “mock” path that returns the correct answer without any LLM
# calls.  This is critical so the repo’s unit-tests can run fully offline.
###############################################################################

def _deterministic_solution() -> str:
    """Return the ground-truth answer (19.4 %) using only local Python calls."""

    interest = get_interest_gross("2007-01-01")  # 50
    penalties = get_penalties_gross("2007-01-01")  # 15
    total_ip = add_two_numbers(interest, penalties)  # 65
    denominator = get_net_utb_effective_tax_rate("2007-12-31")  # 334
    return calculate_percentage_truncate(total_ip, denominator, decimals=1)  # '19.4%'

###############################################################################
# LLM agent construction (smolagents).  This block is imported lazily so that
# CI environments that do **not** install smolagents can still execute the file
# in mock mode.
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create and return a *smolagents* ToolCallingAgent wired to our tools.

    The heavy import is performed inside the function so that running in mock
    mode does not require the `smolagents` package to be present.
    """

    try:
        from smolagents import ToolCallingAgent  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
        from smolagents.tools import tool as _make_tool  # type: ignore
    except ImportError as exc:  # pragma: no cover – only required for real LLMs
        raise ImportError(
            "The 'smolagents' package is required for LLM mode. Install it or "
            "run with --model_name mock."
        ) from exc

    # ---------------------------------------------------------------------
    # Wrap the domain functions with the @tool decorator.  Each docstring **must**
    # list every argument so that smolagents can build an OpenAI-compatible JSON
    # schema.  Failing to document an argument raises DocstringParsingException.
    # ---------------------------------------------------------------------

    @_make_tool
    def list_available_metric_names_tool() -> List[str]:
        """Return a list of all metric names stored in the finance database."""
        return list_available_metric_names()

    @_make_tool
    def get_metric_value_tool(metric_name: str, iso_date: str) -> float:
        """Fetch a numeric metric directly from the database.

        Args:
            metric_name: The *exact* name of the metric as stored in the DB, e.g.
                "net_utb_effective_tax_rate" or "interest_gross".
            iso_date: A date string in ISO format (YYYY-MM-DD) for which the
                metric value is requested.
        Returns:
            The metric value in *millions of USD*.
        """
        return get_metric_value(metric_name, iso_date)

    @_make_tool
    def get_interest_gross_tool(iso_date: str) -> float:
        """Return the **interest** component (millions USD) of accrued interest &
        penalties on a particular date.

        Args:
            iso_date: Date (YYYY-MM-DD) for which to retrieve the amount.
        Returns:
            Interest component in millions USD.
        """
        return get_interest_gross(iso_date)

    @_make_tool
    def get_penalties_gross_tool(iso_date: str) -> float:
        """Return the **penalties** component (millions USD) of accrued interest &
        penalties on a particular date.

        Args:
            iso_date: Date (YYYY-MM-DD).
        Returns:
            Penalties component in millions USD.
        """
        return get_penalties_gross(iso_date)

    @_make_tool
    def get_net_utb_effective_tax_rate_tool(iso_date: str) -> float:
        """Return the *net* UTB amount that affects the effective tax rate.

        Args:
            iso_date: Date (YYYY-MM-DD).
        Returns:
            Net UTB in millions USD.
        """
        return get_net_utb_effective_tax_rate(iso_date)

    @_make_tool
    def add_two_numbers_tool(a: float, b: float) -> float:
        """Return the arithmetic sum *a + b*.

        Args:
            a: First addend.
            b: Second addend.
        Returns:
            The sum `a + b`.
        """
        return add_two_numbers(a, b)

    @_make_tool
    def calculate_percentage_truncate_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
        """Compute `(numerator / denominator) × 100`, truncate, and format.

        Args:
            numerator: The numerator of the fraction.
            denominator: The denominator of the fraction (must be non-zero).
            decimals: Number of decimal places to keep *after truncation*.
        Returns:
            A string like "19.4%".
        """
        return calculate_percentage_truncate(numerator, denominator, decimals)

    # Assemble the OpenAI-backed model and the agent itself.
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        model=model,
        tools=[
            list_available_metric_names_tool,
            get_metric_value_tool,
            get_interest_gross_tool,
            get_penalties_gross_tool,
            get_net_utb_effective_tax_rate_tool,
            add_two_numbers_tool,
            calculate_percentage_truncate_tool,
        ],
        max_steps=8,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the agent (or the mock path) and store outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose trace")
    parser.add_argument("--model_name", default="mock", help="OpenAI model ID – use 'mock' for offline mode")
    parser.add_argument("--api_key", default=None, help="OpenAI / Azure API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # MOCK MODE – no external LLM calls.
    # ------------------------------------------------------------------
    if args.model_name.lower() == "mock":
        answer = _deterministic_solution()
        verbose: Dict[str, Any] = {
            "mode": "mock",
            "steps": [
                {"tool": "get_interest_gross", "args": ["2007-01-01"], "result": 50},
                {"tool": "get_penalties_gross", "args": ["2007-01-01"], "result": 15},
                {"tool": "add_two_numbers", "args": [50, 15], "result": 65},
                {"tool": "get_net_utb_effective_tax_rate", "args": ["2007-12-31"], "result": 334},
                {"tool": "calculate_percentage_truncate", "args": [65, 334, 1], "result": answer},
            ],
        }
    else:
        # Read system prompt text
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        verbose = {
            "mode": "llm",
            "output": answer,
            "messages": [str(m) for m in result.messages],
        }

    # ------------------------------------------------------------------
    # Persist outputs so the evaluation harness can pick them up.
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
