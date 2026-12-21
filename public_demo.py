"""Bounded, independent synthetic browser workspaces for public hosting."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import demo_scenario
import lifecycle as lc

ORGANIZATIONS = ("Acme Support (fictional)", "Northstar Support (fictional)")
OWNERS = ("Demo operator", "Billing reviewer", "Technical reviewer")
RESOLUTIONS = (
    "Synthetic refund approved; no money moved.",
    "Synthetic login issue resolved; no account changed.",
    "Synthetic order status provided; no real order exists.",
)
SAMPLE_MESSAGES = dict(demo_scenario.SAMPLES)

def enabled():
    # Render sets RENDER=true for its managed runtime. Use public mode even if
    # an existing service still uses the older dashboard.py start command.
    return os.environ.get("RELAY_PUBLIC_DEMO") == "1" or os.environ.get("RENDER") == "true"

class Workspace:
    """One temporary directory per Streamlit session, never the shared FDE_DB."""
    def __init__(self):
        self._directory = TemporaryDirectory(prefix="relay-public-demo-")
        self.path = str(Path(self._directory.name) / "session.sqlite")

    def close(self):
        self._directory.cleanup()

def workspace(state):
    if "relay_public_workspace" not in state:
        state["relay_public_workspace"] = Workspace()
    return state["relay_public_workspace"]

def reset(state):
    current = state.pop("relay_public_workspace", None)
    if current is not None:
        current.close()
    for key in ("isolated_demo_report", "delivery_result"):
        state.pop(key, None)

def submit_sample(path, category):
    """Only three fixed external event identifiers, one case per category."""
    if category not in SAMPLE_MESSAGES:
        raise ValueError("Select a supported synthetic sample.")
    return lc.intake(path, uuid4().hex, SAMPLE_MESSAGES[category],
                     async_shadow=False, idempotency_key=f"relay-demo-v1:{category}")

def load_samples(path):
    return [submit_sample(path, key) for key in SAMPLE_MESSAGES]

def mock_notification(path, case):
    import delivery
    # The injected transport acknowledges locally, with no network access.
    return delivery.deliver(path, case, transport=lambda _: None)

def mock_crm(path, case):
    import crm_sync
    return crm_sync.sync(path, case, transport=lambda payload: "mock-crm-" + payload["case_id"])
