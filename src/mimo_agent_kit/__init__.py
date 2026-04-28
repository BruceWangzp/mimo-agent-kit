"""mimo-agent-kit — minimal framework for building MiMo-orchestrated tool-calling agents."""

from .client import MiMoClient
from .orchestrator import Orchestrator, RunResult, Step
from .registry import Registry, tool

__all__ = ["MiMoClient", "Orchestrator", "RunResult", "Step", "Registry", "tool"]
__version__ = "0.1.0"
