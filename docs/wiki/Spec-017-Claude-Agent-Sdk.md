# Specification: Claude Agent SDK Integration
<!-- Auto-generated from specs/017-claude-agent-sdk/spec.md -->
<!-- Generated: 2026-02-11T06:50:35.706821+00:00 -->

| Property | Value |
|----------|-------|
| **Spec Id** | 017-claude-agent-sdk |
| **Status** | complete |
| **Created** | 2026-02-08 |
| **Author** | Claude Opus 4.5 |
| **Depends On** | 007-slate-design-system, 011-schematic-diagram-sdk |

## Contents

- [Overview](#overview)
- [Architecture](#architecture)
  - [High-Level System Architecture](#high-level-system-architecture)
  - [Component Relationships](#component-relationships)
- [Core Components](#core-components)
  - [1. Tool Registration System](#1-tool-registration-system)
  - [2. Hook System (ActionGuard Integration)](#2-hook-system-actionguard-integration)
  - [3. Subagent System](#3-subagent-system)
  - [4. Agent Options Builder](#4-agent-options-builder)
- [Session Management](#session-management)
  - [Session Lifecycle](#session-lifecycle)
  - [Programmatic Session Creation](#programmatic-session-creation)
  - [Hook Registration](#hook-registration)
- [MCP Server Integration](#mcp-server-integration)
  - [Server Configuration](#server-configuration)
  - [Tool Naming Convention](#tool-naming-convention)
  - [Server Protocol Flow](#server-protocol-flow)
- [Permission Bypass with Security](#permission-bypass-with-security)
  - [Security Model](#security-model)
  - [ActionGuard Rules](#actionguard-rules)
  - [Settings Configuration](#settings-configuration)
- [Vendor SDK Integration](#vendor-sdk-integration)
  - [OpenAI Agents SDK Integration](#openai-agents-sdk-integration)
  - [AutoGen SDK Integration](#autogen-sdk-integration)
- [CLI Interface](#cli-interface)
  - [Available Commands](#available-commands)
  - [Example Output](#example-output)
- [Implementation Files](#implementation-files)
  - [Core Files](#core-files)
  - [Behavior Files](#behavior-files)
  - [Audit Files](#audit-files)
- [Data Flow Diagram](#data-flow-diagram)
- [Success Metrics](#success-metrics)
- [Security Considerations](#security-considerations)
  - [Threat Model](#threat-model)
  - [Audit Requirements](#audit-requirements)
- [Theme Lock Declaration](#theme-lock-declaration)
- [References](#references)

---

## Overview

This specification defines the **Claude Agent SDK Integration** for SLATE, providing a comprehensive framework for programmatic interaction with Claude Code through the Agent SDK. The integration enables session management, tool registration, MCP protocol support, hook-based security through ActionGuard, and permission bypass with enterprise-grade security guarantees.

SLATE's Claude Agent SDK integration follows the principle of **secure by default, permissive by configuration** - all operations pass through ActionGuard validation before execution, enabling permission bypass without sacrificing security.

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define comprehensive framework for programmatic interaction with Claude Code through Agent SDK, Enable session management, Support tool registration
> **Implementation Notes**: Design the integration to follow 'secure by default, permissive by configuration' principle.
> **Risks**: Complexity in implementing secure permission bypass without compromising security, Potential performance overhead due to ActionGuard validation

</details>

## Architecture

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define the architecture for integrating Claude Agent SDK
> **Implementation Notes**: Ensure compatibility with existing systems and follow best practices for SDK integration.
> **Risks**: Compatibility issues with existing systems, Complexity in integrating SDK functionalities

</details>

### High-Level System Architecture

```
+============================================================================+
|                         CLAUDE AGENT SDK INTEGRATION                        |
+============================================================================+
|                                                                             |
|  +-----------------+     +------------------+     +--------------------+    |
|  |  Claude Code    |     |  SLATE Hooks     |     |   SLATE Tools      |    |
|  |  (Host Agent)   |<--->|  (ActionGuard)   |<--->|   (MCP Server)     |    |
|  +-----------------+     +------------------+     +--------------------+    |
|          |                       |                        |                 |
|          v                       v                        v                 |
|  +-----------------+     +------------------+     +--------------------+    |
|  |  Session        |     |  PreToolUse      |     |  slate_status      |    |
|  |  Management     |     |  PostToolUse     |     |  slate_workflow    |    |
|  |                 |     |  UserPrompt      |     |  slate_gpu         |    |
|  +-----------------+     +------------------+     |  slate_orchestrator|    |
|          |                       |               |  slate_ai          |    |
|          v                       v               |  slate_k8s         |    |
|  +-----------------+     +------------------+     +--------------------+    |
|  |  Agent Options  |     |  Audit Trail     |                              |
|  |  Builder        |     |  (.slate_audit)  |                              |
|  +-----------------+     +------------------+                              |
|                                                                             |
+============================================================================+
```

> *AI Note*: This section outlines the high-level system architecture for integrating Claude Agent SDK.

### Component Relationships

```
                           SLATE WORKSPACE
                                 |
         +----------------------+----------------------+
         |                      |                      |
         v                      v                      v
   .claude/settings.json   .mcp.json        slate/claude_agent_sdk_integration.py
         |                      |                      |
         v                      v                      v
   +------------+         +------------+         +------------+
   | Behavior   |         | MCP Server |         | SDK Tools  |
   | Profile    |         | Config     |         | & Hooks    |
   +------------+         +------------+         +------------+
         |                      |                      |
         +----------------------+----------------------+
                                |
                                v
                    +------------------------+
                    |   ActionGuard          |
                    |   Security Layer       |
                    +------------------------+
                                |
                    +-----------+-----------+
                    |           |           |
                    v           v           v
              Bash Cmds    File Ops    K8s Manifests
```

> *AI Note*: This section illustrates the relationships and dependencies among components in the Claude Agent SDK Integration.

## Core Components

<details>
<summary>AI Analysis</summary>

> **Requirements**: Identify core components, Ensure compatibility with Claude Agent SDK
> **Implementation Notes**: Review existing SDK documentation and APIs for integration points.
> **Risks**: Incompatibility issues, Changes in SDK leading to breaking changes

</details>

### 1. Tool Registration System

| Tool | Description | Input Schema |
|------|-------------|--------------|
| `slate_status` | Check SLATE system status including GPU, services, and runtime health | `format: quick\|full\|json` |
| `slate_workflow` | Manage SLATE task workflow queue - view, cleanup, or enforce rules | `action: status\|cleanup\|enforce` |
| `slate_gpu` | Manage dual-GPU load balancing for Ollama LLMs | `action: status\|configure\|preload` |
| `slate_orchestrator` | Control SLATE orchestrator - start, stop, or check service status | `action: start\|stop\|status` |
| `slate_ai` | Execute AI tasks using SLATE's unified backend (routes to free local LLMs) | `task: string, check_status: boolean` |
| `slate_k8s` | Deploy and manage SLATE on Kubernetes | `action: status\|deploy\|teardown\|logs, service?: string` |

> *AI Note*: Develop a tool registration system for managing various aspects of the SLATE platform.

### 2. Hook System (ActionGuard Integration)

**PII/Credential Scanning:**
```python
async def user_prompt_scan(
    self,
    input_data: Dict[str, Any],
    tool_use_id: str,
    context: Dict[str, Any]
) -> Dict[str, Any]:
    """Scan user prompts for PII/credentials."""
    pii_patterns = [
        r'api[_-]?key\s*[:=]\s*[\'"]?[\w-]+',
        r'password\s*[:=]\s*[\'"]?[\w-]+',
        r'sk-[a-zA-Z0-9]{20,}',  # OpenAI-style keys
        r'ghp_[a-zA-Z0-9]{36}',  # GitHub PAT
    ]
    # Returns "ask" decision if credential detected
```

> *AI Note*: Implement PII/Credential scanning in user prompts using regex patterns.

### 3. Subagent System

| Agent | Purpose | Allowed Tools |
|-------|---------|---------------|
| `slate-operator` | Infrastructure management, deployments, service health | `mcp__slate__*`, `Bash`, `Read`, `Glob` |
| `slate-code-reviewer` | Code quality and security reviews | `Read`, `Glob`, `Grep` |
| `slate-test-runner` | Test execution and coverage analysis | `Bash`, `Read`, `Glob` |
| `slate-docs-generator` | Documentation generation and updates | `Read`, `Write`, `Glob`, `Grep` |

> *AI Note*: This section outlines the four subagents of the Slate system, each with its specific purpose and allowed tools.

### 4. Agent Options Builder

```python
{
    "allowed_tools": [...],
    "permission_mode": "bypassPermissions" | "default",
    "mcp_servers": {
        "slate": {
            "command": ".venv/Scripts/python.exe",
            "args": ["slate/mcp_server.py"],
            "env": {
                "SLATE_WORKSPACE": "...",
                "SLATE_BEHAVIOR": "operator",
                "SLATE_ACTIONGUARD": "enabled"
            }
        }
    },
    "hooks": {
        "PreToolUse": [...],
        "PostToolUse": [...],
        "UserPromptSubmit": [...]
    },
    "agents": {...},  # Subagent definitions
    "cwd": "...",
    "system_prompt": "..."
}
```

> *AI Note*: This section outlines the configuration options for the agent, including tools, permissions, MCP servers, hooks, subagents, and system prompt.

## Session Management

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement session management for Claude Agent SDK integration
> **Implementation Notes**: Use session IDs to maintain context between user interactions
> **Risks**: Compatibility issues with existing SDK versions, Performance impact due to increased data storage

</details>

### Session Lifecycle

```
                    SESSION LIFECYCLE
                          |
    +---------------------+---------------------+
    |                     |                     |
    v                     v                     v
+--------+          +---------+          +---------+
| CREATE |    -->   | ACTIVE  |    -->   | CLOSE   |
|        |          |         |          |         |
| Options|          | Execute |          | Audit   |
| Hooks  |          | Tools   |          | Cleanup |
| MCP    |          | Subagent|          |         |
+--------+          +---------+          +---------+
```

> *AI Note*: This section defines the session lifecycle with states CREATE, ACTIVE, and CLOSE.

### Programmatic Session Creation

```python
from claude_agent_sdk import query, ClaudeAgentOptions
from slate.claude_agent_sdk_integration import get_slate_agent_options

# Create options for SLATE operator mode
options = ClaudeAgentOptions(**get_slate_agent_options(mode="operator"))

# Execute queries
async for message in query(prompt="Check SLATE status", options=options):
    print(message)
```

> *AI Note*: This section outlines how to programmatically create sessions using the Claude Agent SDK and integrate it with SLATE operator mode.

### Hook Registration

```python
from claude_agent_sdk import ClaudeAgentOptions, HookMatcher
from slate.claude_agent_sdk_integration import create_slate_hooks

hooks = create_slate_hooks()

options = ClaudeAgentOptions(
    hooks={
        "PreToolUse": [
            HookMatcher(matcher="Bash", hooks=[hooks.pre_tool_use_bash]),
            HookMatcher(matcher="Write|Edit", hooks=[hooks.pre_tool_use_write]),
        ],
        "PostToolUse": [
            HookMatcher(matcher=".*", hooks=[hooks.post_tool_use_audit]),
        ],
        "UserPromptSubmit": [
            HookMatcher(matcher=".*", hooks=[hooks.user_prompt_scan]),
        ],
    }
)
```

> *AI Note*: This section specifies the registration of hooks for tool use and user prompt events.

## MCP Server Integration

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with MCP server, Claude Agent SDK Integration
> **Implementation Notes**: This section is already marked as complete.

</details>

### Server Configuration

The SLATE MCP server is configured in `.mcp.json`:

```json
{
  "mcpServers": {
    "slate": {
      "command": "${workspaceFolder}/.venv/Scripts/python.exe",
      "args": ["slate/mcp_server.py"],
      "cwd": "${workspaceFolder}",
      "env": {
        "PYTHONPATH": "${workspaceFolder}",
        "SLATE_BEHAVIOR": "operator",
        "SLATE_ACTIONGUARD": "enabled"
      }
    }
  }
}
```

> *AI Note*: This section specifies the configuration of the SLATE MCP server.

### Tool Naming Convention

MCP tools follow the pattern: `mcp__<server>__<tool_name>`

```
mcp__slate__slate_status       # Status check
mcp__slate__slate_workflow     # Workflow management
mcp__slate__slate_gpu          # GPU management
mcp__slate__slate_orchestrator # Service control
mcp__slate__slate_ai           # AI task execution
mcp__slate__slate_k8s          # K8s deployment
```

> *AI Note*: This section defines the naming convention for MCP tools.

### Server Protocol Flow

```
Claude Code                    MCP Server                    SLATE Backend
    |                              |                              |
    |  tools/list                  |                              |
    |----------------------------->|                              |
    |                              |                              |
    |  {tools: [...]}              |                              |
    |<-----------------------------|                              |
    |                              |                              |
    |  tools/call: slate_status    |                              |
    |----------------------------->|                              |
    |                              |  SlateStatus()               |
    |                              |----------------------------->|
    |                              |                              |
    |                              |  {gpu: ..., services: ...}   |
    |                              |<-----------------------------|
    |                              |                              |
    |  {content: [{type: "text"}]} |                              |
    |<-----------------------------|                              |
```

> *AI Note*: This section outlines the protocol flow between Claude Code, MCP Server, and SLATE Backend.

## Permission Bypass with Security

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement permission bypass with security
> **Implementation Notes**: Ensure secure implementation to prevent unauthorized access
> **Risks**: Security vulnerabilities, Compliance issues

</details>

### Security Model

```
+===========================================================================+
|                    PERMISSION BYPASS SECURITY MODEL                        |
+===========================================================================+
|                                                                            |
|  USER REQUEST                                                              |
|       |                                                                    |
|       v                                                                    |
|  +--------------------+     +--------------------+                         |
|  | Claude Code Agent  |---->| PreToolUse Hook    |                         |
|  +--------------------+     +--------------------+                         |
|                                    |                                       |
|                                    v                                       |
|                             +-------------+                                |
|                             | ActionGuard |                                |
|                             +-------------+                                |
|                                    |                                       |
|                    +---------------+---------------+                       |
|                    |               |               |                       |
|                    v               v               v                       |
|              +----------+   +----------+   +-----------+                   |
|              | ALLOWED  |   | BLOCKED  |   | ASK USER  |                   |
|              +----------+   +----------+   +-----------+                   |
|                    |               |               |                       |
|                    v               |               v                       |
|              +----------+          |        +----------+                   |
|              | EXECUTE  |          |        | PROMPT   |                   |
|              +----------+          |        +----------+                   |
|                    |               |               |                       |
|                    v               v               v                       |
|              +----------------------------------------+                    |
|              |            AUDIT LOG                   |                    |
|              +----------------------------------------+                    |
|                                                                            |
+===========================================================================+
```

> *AI Note*: The security model intercepts user requests, evaluates permissions using an ActionGuard, and logs all actions.

### ActionGuard Rules

| Category | Blocked Patterns | Reason |
|----------|------------------|--------|
| Code Injection | `eval(`, `exec(os`, `__import__(` | Prevent arbitrary code execution |
| Destructive | `rm -rf /`, `subprocess.call.*shell=True` | Prevent system damage |
| Network Binding | `0.0.0.0` | Force localhost-only binding |
| External APIs | `api.openai.com`, `api.anthropic.com` | Enforce local-first policy |
| K8s Privilege | `privileged: true`, `hostNetwork: true` | Prevent container escape |

> *AI Note*: Implement ActionGuard Rules to enforce security policies by blocking specific patterns and behaviors.

### Settings Configuration

The `.claude/settings.json` enables permission bypass with ActionGuard:

```json
{
  "behavior": {
    "profile": "slate-operator",
    "description": "SLATE System Operator with permission bypass and ActionGuard security"
  },
  "permissions": {
    "mode": "bypassWithActionGuard",
    "actionGuardEnabled": true,
    "confirmDestructive": false,
    "confirmExternal": false,
    "allow": [
      "Bash(*)",
      "Read(*)",
      "Write(*)",
      "mcp__slate__*(*)"
    ]
  }
}
```

> *AI Note*: This section defines the settings configuration for permission bypass with ActionGuard.

## Vendor SDK Integration

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with Claude Agent SDK, Status is complete
> **Implementation Notes**: This section does not provide any implementation details.

</details>

### OpenAI Agents SDK Integration

```python
def get_sdk_agents() -> Dict[str, Any]:
    """Create proper Agent objects from the vendor openai-agents-python SDK."""
    guardrail = _create_sdk_action_guard_guardrail()

    operator_agent = SDKAgent(
        name="slate_operator",
        instructions="...",
        handoffs=[
            sdk_handoff(docs_agent),
            sdk_handoff(test_agent),
            sdk_handoff(reviewer_agent),
        ],
        input_guardrails=[guardrail] if guardrail else [],
    )
    return {"slate-operator": operator_agent, ...}
```

> *AI Note*: This section specifies integrating the OpenAI Agents SDK and creating Agent objects using the provided SDK.

### AutoGen SDK Integration

SLATE also integrates with Microsoft AutoGen for multi-agent conversations:

```python
from slate.vendor_autogen_sdk import (
    Agent as AutoGenAgent,
    BaseAgent as AutoGenBaseAgent,
    AgentRuntime as AutoGenRuntime,
    ClosureAgent as AutoGenClosureAgent,
    MessageContext as AutoGenMessageContext,
    SDK_AVAILABLE as AUTOGEN_SDK_AVAILABLE,
)
```

> *AI Note*: This section specifies integration with Microsoft AutoGen for multi-agent conversations.

## CLI Interface

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement a Command Line Interface (CLI) for the Claude Agent SDK, The CLI should integrate with the existing SDK
> **Implementation Notes**: Use a library like Click or argparse to create the CLI.
> **Risks**: Compatibility issues between CLI and SDK, Complexity in handling command-line arguments

</details>

### Available Commands

```bash
# List available SLATE tools
python slate/claude_agent_sdk_integration.py --list-tools

# List available subagents
python slate/claude_agent_sdk_integration.py --list-agents

# Show agent options for a mode
python slate/claude_agent_sdk_integration.py --show-options --mode operator

# Run integration test
python slate/claude_agent_sdk_integration.py --test
```

> *AI Note*: This section specifies the available commands for interacting with the Claude Agent SDK Integration.

### Example Output

```
SLATE Custom Tools:
==================================================
  slate_status
    Check SLATE system status including GPU, services, and runtime health

  slate_workflow
    Manage SLATE task workflow queue - view, cleanup, or enforce rules

  slate_gpu
    Manage dual-GPU load balancing for Ollama LLMs

  slate_orchestrator
    Control SLATE orchestrator - start, stop, or check service status

  slate_ai
    Execute AI tasks using SLATE's unified backend (routes to free local LLMs)

  slate_k8s
    Deploy and manage SLATE on Kubernetes
```

> *AI Note*: This section outlines the implementation of custom tools for SLATE system management, GPU handling, orchestrator control, AI task execution, and Kubernetes deployment.

## Implementation Files

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement the Claude Agent SDK integration
> **Implementation Notes**: The SDK should be integrated as per the provided specification
> **Risks**: Compatibility issues with existing systems, Potential changes in SDK API or behavior

</details>

### Core Files

| File | Purpose |
|------|---------|
| `slate/claude_agent_sdk_integration.py` | Main SDK integration module |
| `slate/action_guard.py` | Security validation layer |
| `slate/mcp_server.py` | MCP protocol server implementation |
| `.claude/settings.json` | Claude Code configuration |
| `.claude/settings.local.json` | Permission override settings |
| `.mcp.json` | MCP server configuration |

> *AI Note*: This section outlines the core files required for Claude Agent SDK integration.

### Behavior Files

| File | Purpose |
|------|---------|
| `.claude/behaviors/slate-operator.md` | Operator behavior profile |
| `.claude/behaviors/slate-protocols.md` | Protocol definitions (P001-P010) |
| `.claude/hooks.json` | Hook configuration |

> *AI Note*: This section defines the behavior files required for Claude Agent SDK Integration.

### Audit Files

| File | Purpose |
|------|---------|
| `.slate_audit/claude_agent.log` | Tool execution audit trail |
| `.slate_audit/actionguard.log` | ActionGuard decision log |

> *AI Note*: This section specifies the requirement for maintaining audit trails of tool execution and ActionGuard decisions.

## Data Flow Diagram

```
                        COMPLETE DATA FLOW
                              |
+-----------------------------+-----------------------------+
|                             |                             |
v                             v                             v
USER PROMPT              MCP TOOL CALL                 SUBAGENT CALL
    |                         |                             |
    v                         v                             v
UserPromptSubmit         PreToolUse                   PreToolUse
Hook (PII Scan)          Hook (ActionGuard)           Hook (ActionGuard)
    |                         |                             |
    |     +-------------------+                             |
    |     |                                                 |
    v     v                                                 v
+---------------+                                   +---------------+
| Claude Code   |                                   | Subagent      |
| Session       |                                   | Execution     |
+---------------+                                   +---------------+
    |     |                                                 |
    |     +-------------------+                             |
    |                         |                             |
    v                         v                             v
PostToolUse              PostToolUse                  PostToolUse
Hook (Audit)             Hook (Audit)                 Hook (Audit)
    |                         |                             |
    +-------------------------+-----------------------------+
                              |
                              v
                    +-------------------+
                    | .slate_audit/     |
                    | claude_agent.log  |
                    +-------------------+
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Create a data flow diagram for the Claude Agent SDK integration, Include user prompt submission, tool calls, and subagent calls with respective hooks, Log audit information to .slate_audit/claude_agent.log
> **Implementation Notes**: Ensure proper handling of PII data during scanning and implement ActionGuard hooks for tool calls and subagent execution.
> **Risks**: Data privacy concerns if PII is not handled properly, Performance issues due to excessive tool calls or subagent executions

</details>

## Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Hook Latency | < 10ms | Time from hook trigger to decision |
| ActionGuard Accuracy | 100% | No blocked patterns executed |
| Tool Registration | 6 tools | All SLATE tools registered |
| Subagent Coverage | 4 agents | All domains covered |
| Audit Completeness | 100% | All tool executions logged |

<details>
<summary>AI Analysis</summary>

> **Requirements**: Hook Latency should be less than 10ms, ActionGuard Accuracy should be 100%, 6 tools should be registered for Tool Registration
> **Implementation Notes**: Implement timers for Hook Latency, logging for Audit Completeness, and counters for Tool Registration and Subagent Coverage.
> **Risks**: Meeting the strict latency requirement may be challenging, Ensuring 100% accuracy in ActionGuard might require extensive testing

</details>

## Security Considerations

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement secure communication between agent and SDK, Ensure data encryption at rest and in transit, Authenticate users with strong credentials
> **Implementation Notes**: Consider using industry-standard security protocols like TLS for communication, AES-256 for encryption, and OAuth for authentication.
> **Risks**: Security vulnerabilities leading to data breaches, Compliance issues due to inadequate security measures, Performance overhead from implementing heavy security protocols

</details>

### Threat Model

| Threat | Mitigation |
|--------|------------|
| Command injection | ActionGuard pattern matching |
| Credential exposure | PII scanner in UserPromptSubmit |
| Network escape | 0.0.0.0 binding blocked |
| Privilege escalation | K8s security patterns |
| Unauthorized API calls | Domain blocklist |

> *AI Note*: This section outlines threats and their mitigations for Claude Agent SDK Integration.

### Audit Requirements

1. All tool executions logged with timestamp, tool_use_id, and input summary
2. ActionGuard decisions logged with pattern matched and decision reason
3. PII scan detections logged with redacted pattern
4. Session lifecycle events (create, close) logged

> *AI Note*: This section outlines the requirements for logging and auditing events within the Claude Agent SDK Integration.

## Theme Lock Declaration

```
+---------------------------------------------------------------+
|            CLAUDE AGENT SDK SPECIFICATION LOCK                 |
+---------------------------------------------------------------+
|                                                               |
|  Version: 1.0.0                                               |
|  Status: LOCKED                                               |
|  Date: 2026-02-08                                             |
|                                                               |
|  The following are immutable:                                 |
|  - Hook event names (PreToolUse, PostToolUse, UserPrompt)     |
|  - ActionGuard blocked patterns                               |
|  - Tool input schema structures                               |
|  - Permission mode values                                     |
|  - Audit log format                                           |
|                                                               |
|  Additive improvements only. No breaking changes.             |
|                                                               |
+---------------------------------------------------------------+
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Immutable hook event names, Immutable action guard blocked patterns, Immutable tool input schema structures
> **Implementation Notes**: No breaking changes allowed, only additive improvements.
> **Risks**: Difficulty in making future-breaking changes due to immutability requirement

</details>

## References

- **Claude Agent SDK Documentation**: https://docs.anthropic.com/claude-code/sdk
- **MCP Protocol Specification**: https://modelcontextprotocol.io/
- **SLATE ActionGuard**: `slate/action_guard.py`
- **SLATE MCP Server**: `slate/mcp_server.py`
- **OpenAI Agents SDK**: `vendor/openai-agents-python/`
- **Microsoft AutoGen**: `vendor/autogen/`

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with Claude Agent SDK, Implement MCP protocol, Use SLATE ActionGuard and MCP Server
> **Implementation Notes**: Ensure compatibility between different SDKs and libraries.
> **Risks**: Version compatibility issues, Potential conflicts in function signatures, Performance overhead due to multiple integrations

</details>

---
*Source: [specs/017-claude-agent-sdk/spec.md](../../../specs/017-claude-agent-sdk/spec.md)*
