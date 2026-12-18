from . import models


def uninstall_hook(env):
    """Revoke test-provider callers; a later installation requires reapproval."""
    env["wd.agent.api.access"]._deactivate_provider_apis("wd_agent_api_test")
