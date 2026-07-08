"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin *proxy layer* that exposes the exact same runtime *Tool* objects that
are already declared in ``agent.py``.  The evaluation harness (see
``agent_runner.py``) simply does::

    from tool_proxy import TOOLS

and expects ``TOOLS`` to be a list of *smolagents* ``Tool`` instances.  Since
``agent.py`` has already wrapped every domain helper via
``@smolagents.tools.tool`` and assembled them into a list called ``TOOLS``, we
can safely re-export that list to avoid code duplication and the risk of the
wrappers drifting out of sync.
"""
from __future__ import annotations

from typing import List

try:
    # Re-use the wrappers defined in `agent.py`.
    from agent import TOOLS as _AGENT_TOOL_LIST  # pylint: disable=import-error
except ImportError as exc:  # pragma: no cover – should not happen in eval env
    raise ImportError(
        "Unable to import the tool list from 'agent.py'. Make sure that file "
        "exists and is free of import errors."
    ) from exc

# ---------------------------------------------------------------------------
# Public re-export expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS: List = list(_AGENT_TOOL_LIST)
