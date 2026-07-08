import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# smolagents – expected to be available inside the evaluation container
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation container provides it
    raise ImportError(
        "The `smolagents` package is required. Install it with\n``pip install smolagents`` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_human_names,
    resolve_metric_name,
    get_metric_values,
    #  ── distraction helpers ──
    list_open_tax_audits,
    get_exchange_rate,
)

###############################################################################
#                            Tool-wrapper helpers                             #
###############################################################################
# Every wrapper is annotated with @_tool so that *smolagents* can automatically
# emit the correct JSON-schema for OpenAI Function-Calling models.             #
###############################################################################


@_tool
def list_all_metric_human_names_tool() -> List[str]:
    """Return every human-readable metric title stored in the data-warehouse."""
    return list_all_metric_human_names()


@_tool
def resolve_metric_name_tool(human_readable: str) -> str:
    """Translate *human_readable* (e.g. "Net provision for interest and penalties")
    to its canonical internal identifier that downstream APIs expect.

    Args:
        human_readable: The exact human-friendly metric label to look up.

    Returns:
        The canonical machine identifier (``metric_name``) corresponding to
        *human_readable*.
    """
    return resolve_metric_name(human_readable)


@_tool
def get_metric_values_tool(metric_name: str, start_year: int, end_year: int) -> Dict[str, float]:
    """Fetch *metric_name* for every fiscal year in the closed interval
    [`start_year`, `end_year`].

    Args:
        metric_name: Canonical identifier obtained via ``resolve_metric_name``.
        start_year: First fiscal year (inclusive).
        end_year:   Last fiscal year (inclusive).

    Returns:
        A mapping ``{"<year>": value}`` where *year* is rendered as a string
        because JSON object keys must be strings.
    """
    # Convert int-keyed dict returned by helper into str-keyed dict for JSON.
    raw = get_metric_values(metric_name, start_year, end_year)
    return {str(k): v for k, v in raw.items()}


# ----------------------------- Distraction tools -----------------------------


@_tool
def list_open_tax_audits_tool() -> List[List]:
    """Return jurisdictions with *open* tax audits & their potential exposure.

    The information is **not** needed to answer the benchmark question but adds
    noise to the tool-space.

    Returns:
        A list of two-element lists ``[jurisdiction, potential_exposure_musd]``.
    """
    return [list(t) for t in list_open_tax_audits()]


@_tool
def get_exchange_rate_tool(date_iso: str, currency: str) -> Optional[float]:
    """Fetch the USD exchange rate for *currency* on *date_iso*.

    Args:
        date_iso:  ISO-8601 calendar date (YYYY-MM-DD).
        currency:  ISO currency code (e.g. "EUR").

    Returns:
        The spot USD rate as a float, or ``null`` if unavailable.
    """
    return get_exchange_rate(date_iso, currency)


###############################################################################
#                               Agent factory                                #
###############################################################################

def build_agent(*, model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a :class:`ToolCallingAgent` wired to the wrappers."""

    tools = [
        list_all_metric_human_names_tool,
        resolve_metric_name_tool,
        get_metric_values_tool,
        # distractions
        list_open_tax_audits_tool,
        get_exchange_rate_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                              CLI entry-point                               #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent and persist both the final answer and trace."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer (plain text)")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the chosen provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    trace = {
        "final_answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()
