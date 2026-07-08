import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents (3rd-party) dependency
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_segment_id as _fetch_segment_id,
    fetch_asset_type_id as _fetch_asset_type_id,
    fetch_useful_life_metric as _fetch_useful_life_metric,
    list_available_metric_names as _list_available_metric_names,
    list_asset_types_for_segment as _list_asset_types_for_segment,
)

###############################################################################
# 1.  Wrap helper functions as *smolagents* tools                             #
###############################################################################

@tool
def fetch_segment_id(name: str) -> int:  # noqa: D401
    """Return the numeric identifier of a business segment.

    Args:
        name: The *exact* business-segment name (case-insensitive), e.g.
            "Transportation and Construction Solutions".

    Returns:
        The internal numeric ID for the provided segment name.
    """
    return _fetch_segment_id(name)


@tool
def fetch_asset_type_id(asset_type_name: str) -> int:  # noqa: D401
    """Return the numeric identifier of an asset type (e.g. "software").

    Args:
        asset_type_name: Human-readable asset-type label stored in the database
            (case-insensitive).

    Returns:
        The internal numeric ID for the specified asset type.
    """
    return _fetch_asset_type_id(asset_type_name)


@tool
def fetch_useful_life_metric(
    segment_id: int,
    asset_type_id: int,
    metric_name: str = "weighted_average",
) -> int:  # noqa: D401
    """Return a useful-life metric (in *years*) for a given segment/asset pair.

    Args:
        segment_id: Numeric identifier of the business segment (see
            ``fetch_segment_id``).
        asset_type_id: Numeric identifier of the asset type (see
            ``fetch_asset_type_id``).
        metric_name: Name of the metric to retrieve. Defaults to
            ``"weighted_average"``.

    Returns:
        The metric value expressed in whole years.
    """
    return _fetch_useful_life_metric(segment_id, asset_type_id, metric_name)


@tool
def list_available_metric_names() -> List[str]:  # noqa: D401
    """List all distinct metric names present in the database.

    Returns:
        A sorted list of metric-name strings (e.g. ["maximum", "median", "weighted_average"]).
    """
    return _list_available_metric_names()


@tool
def list_asset_types_for_segment(segment_name: str) -> List[str]:  # noqa: D401
    """List every asset type that has metrics for the specified segment.

    Args:
        segment_name: Human-readable business-segment name.

    Returns:
        An alphabetically sorted list of asset-type names available for that
        segment.
    """
    return _list_asset_types_for_segment(segment_name)


# Collection of tools we expose to the LLM agent --------------------------------
TOOLS = [
    fetch_segment_id,
    fetch_asset_type_id,
    fetch_useful_life_metric,
    list_available_metric_names,
    list_asset_types_for_segment,
]

###############################################################################
# 2.  Helper to build the ToolCallingAgent                                    #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our finance tools.

    Args:
        model_name: Identifier of the chat model to use.
        api_key: API key for the model provider.
        api_base: Alternate API base URL (for Azure / local proxies, etc.).

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance with tool access.
    """
    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=llm,
        max_steps=12,  # generous for a 3-hop reasoning chain
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3.  CLI entry-point                                                         #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the QA agent with tool access and store its outputs."""

    parser = argparse.ArgumentParser(description="Run the QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="Path to write the agent's *final* answer (plain text).")
    parser.add_argument("--output_verbose", required=True, help="Path to write the agent's detailed JSON trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Optional non-default API base URL.")

    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build and run the agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
