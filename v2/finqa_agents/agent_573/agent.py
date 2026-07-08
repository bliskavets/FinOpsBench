import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – the package is expected to exist in the eval image
    raise ImportError(
        "The 'smolagents' package is required for agent execution but is not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented tool-set
# ---------------------------------------------------------------------------
# NOTE: **all actual data-base access happens inside `tools_augmented.py`.**
# We simply wrap those callables so that smolagents can turn them into JSON-
# compatible Tool objects.
import tools_augmented as ta  # noqa: E402  – local module, available in the same folder

# ---------------------------------------------------------------------------
# smolagents Tool wrappers
# ---------------------------------------------------------------------------
@_tool
def list_segments() -> List[str]:
    """Return the names of all business segments stored in the synthetic DB."""

    return ta.list_segments()


@_tool
def get_segment_id(segment_name: str) -> int:
    """Translate *segment_name* into its numeric identifier.

    Args:
        segment_name: Human-readable segment label – e.g. "CIB Markets" or
            "Firmwide".
    Returns:
        Integer ID of the segment as stored in the `segments` table.
    """

    return ta.get_segment_id(segment_name)


@_tool
def get_net_interest_income_managed(year: int, segment_name: str) -> float:
    """Return managed-basis Net Interest Income for the given segment & year.

    Args:
        year: Fiscal year (e.g. 2016).
        segment_name: Segment whose NII is requested (e.g. "Firmwide").
    Returns:
        Net Interest Income (USD millions).
    """

    return ta.get_net_interest_income_managed(year, segment_name)


@_tool
def get_net_interest_income_reported(year: int, segment_name: str) -> float:
    """Return *reported-basis* Net Interest Income for the given segment & year.

    Args:
        year: Fiscal year (e.g. 2016).
        segment_name: Segment name.
    Returns:
        Reported-basis NII (USD millions). Mostly included as a distraction.
    """

    return ta.get_net_interest_income_reported(year, segment_name)


@_tool
def get_average_interest_earning_assets(year: int, segment_name: str) -> float:
    """Return average interest-earning assets for a segment in a given year.

    Args:
        year: Fiscal year.
        segment_name: Segment name.
    Returns:
        Average interest-earning assets (USD millions). Irrelevant to the
        primary QA task – provided to increase search space complexity.
    """

    return ta.get_average_interest_earning_assets(year, segment_name)


@_tool
def get_exchange_rate(currency: str) -> float:
    """Return the USD exchange rate for *currency*.

    Args:
        currency: 3-letter ISO currency code such as "EUR" or "JPY" (case
            insensitive).
    Returns:
        Units of the foreign currency per 1 USD. Purely a distraction tool.
    """

    return ta.get_exchange_rate(currency)


@_tool
def get_headlines(year: int) -> List[str]:
    """Return corporate headlines stored for *year* (noise).

    Args:
        year: Fiscal year.
    Returns:
        List of short headline strings.
    """

    return ta.get_headlines(year)


@_tool
def firmwide_managed_nii(year: int) -> float:
    """Convenience wrapper for firm-wide managed‐basis NII.

    Args:
        year: Fiscal year.
    Returns:
        Firm-wide managed-basis Net Interest Income (USD millions).
    """

    return ta.firmwide_managed_nii(year)


@_tool
def cib_markets_managed_nii(year: int) -> float:
    """Convenience wrapper for CIB-Markets managed NII.

    Args:
        year: Fiscal year.
    Returns:
        Managed-basis NII for the Corporate & Investment Bank Markets segment
        (USD millions).
    """

    return ta.cib_markets_managed_nii(year)


# ---------------------------------------------------------------------------
# Agent builder
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the above tools.

    Args:
        model_name: OpenAI model identifier, e.g. "gpt-3.5-turbo-0613".
        api_key:   OpenAI API key.
        api_base:  Override base URL for OpenAI-compatible endpoints.
    Returns:
        Configured ToolCallingAgent ready for execution.
    """

    tool_objects = [
        list_segments,
        get_segment_id,
        get_net_interest_income_managed,
        get_net_interest_income_reported,
        get_average_interest_earning_assets,
        get_exchange_rate,
        get_headlines,
        firmwide_managed_nii,
        cib_markets_managed_nii,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,         # generous limit
        verbosity_level=20,   # include reasoning in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the LLM-powered agent and persist both answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent with a system prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can also be set via environment var).")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL for self-hosted deployments.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Extract outputs
    final_answer: str = agent_result.output.strip()
    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }

    # 4️⃣  Persist to disk
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
