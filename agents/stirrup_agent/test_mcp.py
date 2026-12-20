"""Native task MCP declarations reach the adapter without embedding credentials."""
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from harbor.models.agent.context import AgentContext
from harbor.models.task.config import MCPServerConfig
from harbor.environments.base import ExecResult
from agents.stirrup_agent.adapter import StirrupAgent


@pytest.mark.anyio
async def test_declared_mcp_and_secret_refs_are_forwarded():
    with tempfile.TemporaryDirectory() as directory:
        agent = StirrupAgent(
            logs_dir=Path(directory), model_name="openai/local-test",
            output_roots=["/customer/deliverables"],
            context_window_tokens=20000, shell_timeout_sec=60, time_budget_sec=120,
            mcp_servers=[MCPServerConfig(name="customer", transport="streamable-http", url="http://customer:8000/mcp", headers={"Authorization": "Bearer ${CUSTOMER_TOKEN}"})],
            extra_env={"CUSTOMER_TOKEN": "local-header-test", "LITELLM_API_KEY": "local-model-test"},
        )
        environment = SimpleNamespace(upload_file=AsyncMock(), exec=AsyncMock(return_value=ExecResult(return_code=0, stdout="", stderr="")))
        await agent.run("Keep the original task instruction.", environment, AgentContext())
        call = environment.exec.call_args.kwargs
        assert "customer" in call["command"]
        assert "/customer/deliverables" in call["command"]
        assert "local-header-test" not in call["command"]
        assert any(value == "Bearer local-header-test" for key, value in call["env"].items() if key.startswith("MCP_AUTH_"))
        assert "Keep the original task instruction." in call["command"]


def test_mcp_only_option():
    agent = StirrupAgent(logs_dir=Path("unused"), context_window_tokens=20000, shell_timeout_sec=60, time_budget_sec=120, code_enabled=False)
    assert agent.options.code_enabled is False
    assert agent.capabilities.mcp_servers
