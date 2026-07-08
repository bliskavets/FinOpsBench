import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents (must be available in the execution env)
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – required in eval env
    raise ImportError(
        "The 'smolagents' package is required.  Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
#   Domain-specific helper functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_states,
    get_all_state_tax_windows,
    get_current_state_tax_window,
    calculate_year_span,
)

###############################################################################
#                             ───  TOOL WRAPPERS ───                          #
###############################################################################


@_make_tool
def list_available_states_tool(country_code: str = "US") -> List[str]:
    """Return alphabetically-sorted sub-national jurisdictions.

    Args:
        country_code: Two-letter ISO country code whose states / provinces
            should be returned.  The synthetic dataset only supports the value
            "US".

    Returns:
        A list of state names sorted in ascending alphabetical order.
    """

    return list_available_states(country_code)


@_make_tool
def get_all_state_tax_windows_tool(state_name: str) -> List[List[Any]]:
    """Retrieve every recorded tax-examination window for *state_name*.

    Args:
        state_name: Name of the U.S. state (case-insensitive), e.g.
            "mississippi".

    Returns:
        Each element is ``[start_year, end_year, is_current]`` where
        ``is_current`` is a boolean flag.  Lists (instead of tuples) are used
        so that the result is JSON-serialisable.
    """

    windows = get_all_state_tax_windows(state_name)
    return [[w[0], w[1], w[2]] for w in windows]


@_make_tool
def get_current_state_tax_window_tool(state_name: str) -> Optional[Dict[str, int]]:
    """Return the first *currently-open* tax window for ``state_name``.

    Args:
        state_name: State whose open tax window is requested.

    Returns:
        A dictionary ``{"start_year": int, "end_year": int}`` if a current
        window exists; otherwise ``None``.
    """

    return get_current_state_tax_window(state_name)


@_make_tool
def calculate_year_span_tool(start_year: int, end_year: int) -> int:
    """Compute the span of a tax-examination window in **years**.

    Args:
        start_year: Inclusive first year of the window.
        end_year: Inclusive last year of the window.

    Returns:
        The difference ``end_year − start_year``.
    """

    return calculate_year_span(start_year, end_year)


###############################################################################
#                        ───  AGENT CONSTRUCTION ───                         #
###############################################################################

def _build_model(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Return an LLM model or an *offline* stub when ``model_name=='offline_test'``."""

    if model_name == "offline_test":

        class _OfflineStubModel:  # pylint: disable=too-few-public-methods
            """Deterministic mock model for automated, non-networked tests."""

            def chat(self, messages, functions=None, **kwargs):  # noqa: D401, pylint: disable=unused-argument
                window = get_current_state_tax_window("mississippi")
                span = calculate_year_span(window["start_year"], window["end_year"])
                return {"role": "assistant", "content": str(span), "tool_calls": []}

        return _OfflineStubModel()

    # Real online model
    return OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)


def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure the ``ToolCallingAgent`` used in evaluation."""

    tool_objects: List[Tool] = [
        list_available_states_tool,
        get_all_state_tax_windows_tool,
        get_current_state_tax_window_tool,
        calculate_year_span_tool,
    ]

    model = _build_model(model_name, api_key, api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                 ─── CLI ───                                #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point for running the agent from the command line."""

    parser = argparse.ArgumentParser(description="Run the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will contain the agent's reasoning trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key, if required by the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt supplied by the test harness
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose trace (messages may not be directly serialisable)
    verbose_dump: Dict[str, Any] = {
        "output": result.output,
        "messages": [
            m.to_json() if hasattr(m, "to_json") else (m if isinstance(m, dict) else str(m))
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_dump, indent=2))


if __name__ == "__main__":
    main()
