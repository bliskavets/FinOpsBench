"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the list of *smolagents* tools that the evaluation harness
(`agent_runner.py`) expects under the symbolic name ``TOOLS``.

We simply re-export the already-defined, properly decorated Tool objects
from **agent.py** – this avoids code duplication and guarantees that the
exact same wrappers (and doc-strings / JSON-schemas) are used both when
running the standalone agent and when the external runner instantiates its
own ``ToolCallingAgent``.
"""

from __future__ import annotations

# Import the *decorated* tool objects assembled in agent.py.
# `ALL_TOOLS` is a list of Tool instances created via the
# `@smolagents.tools.tool` decorator.
from agent import ALL_TOOLS as TOOLS  # noqa: F401  (re-exported symbol)

# Nothing else to do – the runner will import ``TOOLS`` from this module.