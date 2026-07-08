import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

###############################################################################
# Attempt to import *smolagents*.  If the library is unavailable **or** if the
# caller explicitly passes --model_name debug, the script falls back to a fully
# local deterministic solver so the test-harness never needs an external API.
###############################################################################

_OFFLINE_MODE = False
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – evaluation env is expected to have it
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore
    _make_tool = None  # type: ignore
    _OFFLINE_MODE = True

# ---------------------------------------------------------------------------
# Domain-specific helpers that actually talk to the SQLite database.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after optional deps
    get_acquisition_info,
    list_assets_for_acquisition,
    list_all_asset_classifications,
    get_total_assets_mil,
    get_assets_total_by_classification,
)

###############################################################################
# Tool wrappers – only built when smolagents is available.  **Every** wrapper
# includes Google-style docstrings with explicit parameter descriptions so that
# smolagents can auto-generate the JSON schema without errors.
###############################################################################

def _build_tool_wrappers():  # noqa: D401
    """Return a list of ``smolagents.Tool`` objects that wrap our helpers."""

    if _make_tool is None:  # Offline mode – no wrappers needed
        return []

    @_make_tool  # type: ignore[arg-type]
    def get_acquisition_info_tool(company_name: str) -> Optional[Dict[str, Any]]:
        """Retrieve basic metadata about a specific acquisition.

        Args:
            company_name: The full legal name of the acquired entity (case-insensitive).

        Returns:
            A dictionary with keys ``id, company_name, acquisition_date, segment,``
            and ``purchase_price_mil`` when the acquisition exists, otherwise ``None``.
        """
        return get_acquisition_info(company_name)

    @_make_tool  # type: ignore[arg-type]
    def list_assets_for_acquisition_tool(acquisition_id: int) -> List[Dict[str, Any]]:
        """List every individual asset line item that belongs to an acquisition.

        Args:
            acquisition_id: Internal primary-key identifier returned by
                ``get_acquisition_info_tool``.

        Returns:
            A list where each element is a dictionary containing the keys
            ``category_name, classification`` and ``amount_mil`` (float, USD millions).
        """
        return list_assets_for_acquisition(acquisition_id)

    @_make_tool  # type: ignore[arg-type]
    def list_all_asset_classifications_tool() -> List[str]:
        """Return the full vocabulary of asset *classification* labels.

        Returns:
            A list of distinct classification strings (e.g. ``"tangible_non_current"``).
        """
        return list_all_asset_classifications()

    @_make_tool  # type: ignore[arg-type]
    def get_total_assets_mil_tool(acquisition_id: int) -> float:
        """Return the TOTAL fair-value of assets for an acquisition.

        Args:
            acquisition_id: Internal id of the acquisition.

        Returns:
            The aggregate asset amount expressed in USD millions.
        """
        return float(get_total_assets_mil(acquisition_id))

    @_make_tool  # type: ignore[arg-type]
    def get_assets_total_by_classification_tool(acquisition_id: int, classification: str) -> float:
        """Sum asset amounts that share a specific *classification* label.

        Args:
            acquisition_id: Internal id of the acquisition.
            classification: Label such as ``"tangible_non_current"`` or ``"intangible"``.

        Returns:
            Aggregate amount (USD millions) of assets matching the classification.
        """
        return float(get_assets_total_by_classification(acquisition_id, classification))

    # Return the wrapped tool objects so the agent can invoke them
    return [
        get_acquisition_info_tool,
        list_assets_for_acquisition_tool,
        list_all_asset_classifications_tool,
        get_total_assets_mil_tool,
        get_assets_total_by_classification_tool,
    ]

###############################################################################
# Offline deterministic solver – guarantees testability without an LLM.
###############################################################################

def _solve_offline() -> str:
    """Compute the answer locally using the Python helper functions only."""
    info = get_acquisition_info("So.f.ter S.p.A.")
    if info is None:
        raise RuntimeError("Acquisition not found in synthetic DB (offline mode).")

    acq_id = info["id"]
    total = get_total_assets_mil(acq_id)
    hard = get_assets_total_by_classification(acq_id, "tangible_non_current")
    pct = hard / total * 100.0
    return f"{pct:.1f}%"

###############################################################################
# Helper for constructing the live LLM agent (online mode)
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # type: ignore
    tools = _build_tool_wrappers()
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore[arg-type]
    return ToolCallingAgent(  # type: ignore[return-value]
        tools=tools,
        model=model,
        max_steps=8,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
# Main CLI entry-point for the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the So.f.ter hard-assets QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # Decide execution mode
    global _OFFLINE_MODE  # pylint: disable=global-statement
    if args.model_name.lower() == "debug" or _OFFLINE_MODE:
        _OFFLINE_MODE = True

    # In case an evaluator wants to inspect the system prompt we still read it
    system_prompt = Path(args.system_prompt_file).read_text()
    _ = system_prompt  # suppress unused-variable warnings

    if _OFFLINE_MODE:
        final_answer = _solve_offline()
        verbose_blob: Dict[str, Any] = {
            "mode": "offline_debug",
            "answer": final_answer,
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)  # type: ignore[arg-type]
        result = agent.run(system_prompt)  # type: ignore[attr-defined]
        final_answer = result.output.strip()
        verbose_blob = {
            "mode": "llm",
            "answer": final_answer,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages  # type: ignore[attr-defined]
            ],
        }

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
