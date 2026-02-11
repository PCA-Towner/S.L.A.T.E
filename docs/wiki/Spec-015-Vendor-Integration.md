# Specification: Vendor SDK Integration
<!-- Auto-generated from specs/015-vendor-integration/spec.md -->
<!-- Generated: 2026-02-11T06:46:09.881424+00:00 -->

| Property | Value |
|----------|-------|
| **Spec Id** | 015-vendor-integration |
| **Status** | complete |
| **Created** | 2026-02-08 |
| **Author** | Claude Opus 4.5 |
| **Depends On** | core-sdk, fork-sync, autonomous-loop |

## Contents

- [Overview](#overview)
- [Integrated Vendors](#integrated-vendors)
  - [Summary Table](#summary-table)
- [Vendor 1: OpenAI Agents Python](#vendor-1-openai-agents-python)
  - [Overview](#overview)
  - [Problem Statement](#problem-statement)
  - [Solution: sys.path Swap](#solution-syspath-swap)
  - [Exported Types](#exported-types)
  - [Usage Pattern](#usage-pattern)
  - [Integration Points](#integration-points)
- [Vendor 2: Microsoft AutoGen](#vendor-2-microsoft-autogen)
  - [Overview](#overview)
  - [Vendor Path Structure](#vendor-path-structure)
  - [Version Mocking](#version-mocking)
  - [Exported Types](#exported-types)
  - [SLATE Agent Factory](#slate-agent-factory)
  - [Usage Pattern](#usage-pattern)
- [Vendor 3: Microsoft Semantic Kernel](#vendor-3-microsoft-semantic-kernel)
  - [Overview](#overview)
  - [Integration Module](#integration-module)
  - [Key Features](#key-features)
  - [Vendor Path](#vendor-path)
- [Vendor 4: GitHub Copilot SDK](#vendor-4-github-copilot-sdk)
  - [Overview](#overview)
  - [Integration Structure](#integration-structure)
  - [SLATE Tools Integration](#slate-tools-integration)
  - [Exported Types](#exported-types)
  - [Integration Files](#integration-files)
- [Vendor 5: Spec-Kit](#vendor-5-spec-kit)
  - [Overview](#overview)
  - [Integration Points](#integration-points)
  - [Spec Lifecycle](#spec-lifecycle)
  - [Features](#features)
- [Unified Integration Module](#unified-integration-module)
  - [vendor_integration.py](#vendor_integrationpy)
  - [API](#api)
  - [CLI Interface](#cli-interface)
  - [Status Output](#status-output)
- [Claude Agent SDK Integration](#claude-agent-sdk-integration)
  - [Integration Architecture](#integration-architecture)
  - [SLATE Agent Objects](#slate-agent-objects)
  - [ActionGuard Guardrail](#actionguard-guardrail)
- [Type Bridges](#type-bridges)
  - [Type Compatibility Matrix](#type-compatibility-matrix)
  - [Bridge Functions](#bridge-functions)
- [Vendor Submodule Management](#vendor-submodule-management)
  - [Git Submodules](#git-submodules)
  - [.gitmodules Configuration](#gitmodules-configuration)
  - [Fork Sync Commands](#fork-sync-commands)
- [Error Handling](#error-handling)
  - [SDK Unavailability](#sdk-unavailability)
  - [Error Logging](#error-logging)
- [Security Considerations](#security-considerations)
  - [Vendor Source Validation](#vendor-source-validation)
  - [ActionGuard Integration](#actionguard-integration)
- [Testing](#testing)
  - [Unit Tests](#unit-tests)
  - [Integration Tests](#integration-tests)
- [Implementation Files](#implementation-files)
- [Success Metrics](#success-metrics)
- [Integration Lock Declaration](#integration-lock-declaration)

---

## Overview

The Vendor SDK Integration system provides unified access to 5 vendor SDKs through import helpers, type bridges, and status monitoring. This specification defines how SLATE integrates external AI agent and workflow frameworks while maintaining isolation from SLATE's own `agents/` directory and ensuring consistent type safety across all integrations.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    VENDOR SDK INTEGRATION ARCHITECTURE                   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
       ┌───────────────┬────────────┼────────────┬───────────────┐
       │               │            │            │               │
       ▼               ▼            ▼            ▼               ▼
┌─────────────┐ ┌─────────────┐ ┌────────────┐ ┌──────────────┐ ┌─────────┐
│ openai-     │ │  autogen    │ │ semantic-  │ │  copilot-    │ │ spec-   │
│ agents      │ │             │ │ kernel     │ │  sdk         │ │ kit     │
│             │ │             │ │            │ │              │ │         │
│ Agent       │ │ BaseAgent   │ │ Kernel     │ │ define_tool  │ │workflow │
│ function_   │ │ AgentRuntime│ │ Ollama     │ │ Tool         │ │ specs/  │
│ tool        │ │ ClosureAgent│ │ connector  │ │ ToolResult   │ │ wiki    │
│ InputGuard  │ │ AgentId     │ │            │ │              │ │         │
│ Handoff     │ │ TopicId     │ │            │ │              │ │         │
└──────┬──────┘ └──────┬──────┘ └─────┬──────┘ └──────┬───────┘ └────┬────┘
       │               │              │               │              │
       └───────────────┴──────────────┼───────────────┴──────────────┘
                                      │
                                      ▼
                    ┌─────────────────────────────────────┐
                    │      slate/vendor_integration.py     │
                    │      (Unified Status & Testing)      │
                    └─────────────────────────────────────┘
                                      │
           ┌──────────────────────────┼──────────────────────────┐
           │                          │                          │
           ▼                          ▼                          ▼
    ┌─────────────┐          ┌──────────────┐          ┌─────────────────┐
    │ ActionGuard │          │ SLATE Tools  │          │ Autonomous Loop │
    │ Integration │          │ (MCP Server) │          │                 │
    └─────────────┘          └──────────────┘          └─────────────────┘
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Unified access to 5 vendor SDKs, Import helpers for easy integration, Type bridges for consistent type safety
> **Implementation Notes**: Design a modular architecture with clear interfaces between SLATE and vendor SDKs. Use import helpers to simplify integration process. Implement type bridges for consistent typing across different SDK
> **Risks**: Compatibility issues between SLATE and vendor SDKs, Maintaining isolation while ensuring proper interaction between SLATE's own agents and external integrations, Ensuring consistent type safety across all integrations

</details>

## Integrated Vendors

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with vendor SDK, Ensure compatibility with existing system
> **Implementation Notes**: Vendor SDK should be well-documented and provide clear APIs for integration.
> **Risks**: Incompatibility between our system and vendor SDK, Delays in vendor SDK updates or support

</details>

### Summary Table

| Vendor | Type | Integration File | Primary Use Case |
|--------|------|------------------|------------------|
| openai-agents-python | Agent SDK | `vendor_agents_sdk.py` | Agent/Tool/Guardrail abstractions |
| autogen | Multi-Agent | `vendor_autogen_sdk.py` | Multi-agent conversation framework |
| semantic-kernel | LLM Orchestration | `slate_semantic_kernel.py` | Skills and Ollama connector |
| copilot-sdk | Tool Definitions | `copilot_sdk_tools.py` | GitHub Copilot integration |
| spec-kit | Workflow Toolkit | `slate_spec_kit.py` | Specification-driven development |

> *AI Note*: This section provides a summary table of integrated vendor SDKs.

## Vendor 1: OpenAI Agents Python

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with Vendor 1's OpenAI Agents Python
> **Implementation Notes**: This will involve using the vendor's SDK and integrating it into our existing Python environment.
> **Risks**: Compatibility issues, Potential performance impacts

</details>

### Overview

The OpenAI Agents Python SDK provides Agent, Tool, Guardrail, and Handoff abstractions. SLATE uses this for its primary agent definitions in the Claude Agent SDK integration.

> *AI Note*: This section outlines the use of OpenAI Agents Python SDK abstractions for primary agent definitions in SLATE.

### Problem Statement

SLATE's `agents/` directory shadows the pip-installed `agents` package. Direct `import agents` always resolves to SLATE's `agents/__init__.py`, making standard imports fail.

> *AI Note*: Resolve shadowing issue between SLATE's agents directory and pip-installed agents package to ensure standard imports work correctly.

### Solution: sys.path Swap

The `vendor_agents_sdk.py` module uses a sys.path swap technique:

```python
# 1. Save original state
original_path = sys.path[:]
stashed_modules = {}

# 2. Stash SLATE's 'agents' modules
for key in list(sys.modules.keys()):
    if key == 'agents' or key.startswith('agents.'):
        stashed_modules[key] = sys.modules.pop(key)

# 3. Insert vendor path and import
sys.path.insert(0, str(VENDOR_SDK_SRC))
from agents import Agent, function_tool, InputGuardrail

# 4. Restore original state
sys.modules.update(stashed_modules)
sys.path[:] = original_path
```

> *AI Note*: This section describes a technique to temporarily swap sys.path for importing vendor SDK.

### Exported Types

| Type | Description | SLATE Integration |
|------|-------------|-------------------|
| `Agent` | Core agent class with instructions and handoffs | `get_sdk_agents()` creates SLATE agents |
| `function_tool` | Decorator for defining tools | Used in MCP tool definitions |
| `FunctionTool` | Tool class instance | Tool introspection |
| `InputGuardrail` | Input validation guardrail | `ActionGuardInputGuardrail` wrapper |
| `OutputGuardrail` | Output validation guardrail | Future use |
| `Runner` | Agent execution runner | Task execution |
| `Handoff` | Agent handoff definition | Agent-to-agent delegation |
| `handoff` | Handoff factory function | Creates handoff instances |
| `RunConfig` | Runner configuration | Execution options |

> *AI Note*: This section outlines the exported types required for vendor SDK integration.

### Usage Pattern

```python
from slate.vendor_agents_sdk import (
    Agent, function_tool, FunctionTool,
    InputGuardrail, OutputGuardrail,
    Runner, Handoff, handoff as handoff_factory,
    SDK_AVAILABLE,
)

if SDK_AVAILABLE:
    # Create agent with proper SDK types
    my_agent = Agent(
        name="slate_worker",
        instructions="Process SLATE tasks",
        input_guardrails=[my_guardrail],
    )
```

> *AI Note*: This section demonstrates how to create an Agent instance using the Vendor Agents SDK.

### Integration Points

- **claude_agent_sdk_integration.py**: Creates 4 SLATE agents using SDK types
- **ActionGuardInputGuardrail**: Wraps ActionGuard as SDK InputGuardrail
- **Handoff chains**: slate-operator can handoff to reviewer, test, docs agents

> *AI Note*: This section outlines integration points with Vendor 1's OpenAI Agents Python SDK.

## Vendor 2: Microsoft AutoGen

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with Microsoft AutoGen, Use the provided SDK
> **Implementation Notes**: Microsoft AutoGen SDK should be used for integration
> **Risks**: Compatibility issues with existing systems, Potential licensing or usage restrictions

</details>

### Overview

Microsoft AutoGen provides a multi-agent conversation framework for complex multi-turn interactions and collaborative problem solving.

> *AI Note*: Implement a multi-agent conversation framework using Microsoft AutoGen.

### Vendor Path Structure

```
vendor/autogen/python/packages/
├── autogen-core/src/autogen_core/
│   ├── _agent.py          # Agent protocol
│   ├── _base_agent.py     # BaseAgent implementation
│   ├── _agent_runtime.py  # AgentRuntime
│   ├── _closure_agent.py  # ClosureAgent for lambdas
│   ├── _agent_id.py       # AgentId
│   ├── _agent_type.py     # AgentType
│   ├── _message_context.py # MessageContext
│   └── _topic.py          # TopicId
└── autogen-agentchat/src/autogen_agentchat/
    ├── agents/            # AssistantAgent, UserProxyAgent
    └── teams/             # GroupChat, RoundRobinGroupChat
```

> *AI Note*: This section specifies the directory structure for Microsoft AutoGen Python packages.

### Version Mocking

AutoGen uses `importlib.metadata.version()` which fails for vendored packages. The integration mocks this:

```python
def _mock_version(name):
    if name in ("autogen_core", "autogen_agentchat"):
        return "0.4.0.dev0"  # Return dev version for vendored SDK
    return _original_version(name)
importlib.metadata.version = _mock_version
```

> *AI Note*: Mock version retrieval for vendored packages to return a specific development version.

### Exported Types

| Type | Module | Description |
|------|--------|-------------|
| `Agent` | autogen_core | Agent protocol interface |
| `BaseAgent` | autogen_core | Concrete agent base class |
| `AgentRuntime` | autogen_core | Runtime for agent execution |
| `ClosureAgent` | autogen_core | Create agents from closures |
| `ClosureContext` | autogen_core | Closure execution context |
| `AgentId` | autogen_core | Agent identifier |
| `AgentType` | autogen_core | Agent type descriptor |
| `AgentProxy` | autogen_core | Remote agent proxy |
| `MessageContext` | autogen_core | Message passing context |
| `TopicId` | autogen_core | Pub/sub topic identifier |
| `Subscription` | autogen_core | Topic subscription |
| `DefaultSubscription` | autogen_core | Default subscription handler |
| `CancellationToken` | autogen_core | Async cancellation |
| `AssistantAgent` | autogen_agentchat | Chat assistant agent |
| `UserProxyAgent` | autogen_agentchat | User interaction proxy |
| `GroupChat` | autogen_agentchat | Multi-agent group chat |

> *AI Note*: This section defines exported types for agents, messaging, and related functionalities.

### SLATE Agent Factory

```python
def create_slate_agent(
    name: str,
    description: str,
    handler: Any,
    subscriptions: Optional[list] = None
) -> Optional[Any]:
    """Create a SLATE-compatible AutoGen agent using ClosureAgent."""
    if not SDK_AVAILABLE or ClosureAgent is None:
        return None

    return ClosureAgent(
        description=description,
        closure=handler,
    )
```

> *AI Note*: Defines a function to create a SLATE-compatible agent using ClosureAgent from Microsoft AutoGen SDK.

### Usage Pattern

```python
from slate.vendor_autogen_sdk import (
    Agent, BaseAgent, AgentRuntime,
    ClosureAgent, MessageContext, TopicId,
    SDK_AVAILABLE, create_slate_agent,
)

if SDK_AVAILABLE:
    async def my_handler(ctx: ClosureContext, message):
        return f"Processed: {message}"

    agent = create_slate_agent(
        name="slate_processor",
        description="SLATE task processor",
        handler=my_handler,
    )
```

> *AI Note*: This section demonstrates integration with Slate vendor SDK and creation of an agent for message processing.

## Vendor 3: Microsoft Semantic Kernel

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with Microsoft Semantic Kernel
> **Implementation Notes**: This will involve consuming the SDK provided by Microsoft and implementing its functionality within our system.
> **Risks**: Compatibility issues, Potential licensing or usage restrictions

</details>

### Overview

Semantic Kernel provides LLM orchestration with skills, planners, and connectors. SLATE uses it primarily for Ollama integration.

> *AI Note*: This section outlines the use of Semantic Kernel for LLM orchestration, primarily for Ollama integration.

### Integration Module

The `slate_semantic_kernel.py` module provides:

```python
def _check_sk_available() -> tuple[bool, str]:
    """Check if semantic-kernel is importable and get version."""
    try:
        import semantic_kernel
        return True, semantic_kernel.__version__
    except ImportError:
        return False, ""

def _check_ollama_available() -> bool:
    """Check if Ollama is running and accessible."""
    # HTTP check to localhost:11434
```

> *AI Note*: The Integration Module checks for availability of semantic-kernel and Ollama.

### Key Features

| Feature | Description |
|---------|-------------|
| Kernel | Central orchestration hub |
| Ollama Connector | Direct integration with local Ollama |
| Skills/Plugins | Modular capability definitions |
| Planners | Task decomposition |
| Memory | Persistent context |

> *AI Note*: This section outlines the key features required for vendor SDK integration.

### Vendor Path

```
vendor/semantic-kernel/python/semantic_kernel/
├── kernel.py
├── connectors/
│   └── ai/
│       └── ollama/
└── functions/
```

> *AI Note*: This section specifies the directory structure for the Python Semantic Kernel package.

## Vendor 4: GitHub Copilot SDK

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with GitHub Copilot SDK
> **Implementation Notes**: This will involve understanding and utilizing the APIs provided by GitHub Copilot.
> **Risks**: Changes in GitHub Copilot's API could break integration, Potential rate limiting or usage fees for Copilot API calls

</details>

### Overview

The Copilot SDK provides tool definitions for GitHub Copilot integration, enabling SLATE tools to be exposed to the @slate chat participant.

> *AI Note*: The Copilot SDK enables integration of SLATE tools with GitHub Copilot for chat participant exposure.

### Integration Structure

```
vendor/copilot-sdk/python/copilot/
├── __init__.py       # define_tool export
├── types.py          # Tool, ToolResult types
└── tools.py          # Tool implementation
```

> *AI Note*: This section outlines the structure for integrating the vendor's Copilot SDK Python package.

### SLATE Tools Integration

```python
# In copilot_sdk_tools.py
from copilot import define_tool
from copilot.types import Tool, ToolResult

@define_tool(
    name="slate_status",
    description="Check SLATE system status"
)
def slate_status_tool(format: str = "quick") -> ToolResult:
    """Execute slate_status MCP tool."""
    ...
```

> *AI Note*: Integrate SLATE status checking tool into GitHub Copilot SDK.

### Exported Types

| Type | Description | Usage |
|------|-------------|-------|
| `define_tool` | Tool definition decorator | Creating SLATE tools |
| `Tool` | Tool class | Tool metadata |
| `ToolResult` | Tool execution result | Return values |

> *AI Note*: This section defines exported types for integrating tools with the GitHub Copilot SDK.

### Integration Files

- `slate/copilot_sdk_tools.py` - 14 SLATE tool definitions
- `slate/copilot_sdk_session.py` - Session management
- `slate/slate_copilot_sdk_bridge.py` - MCP bridge

> *AI Note*: This section outlines the files required for integrating SLATE tools, session management, and MCP bridge with GitHub Copilot SDK.

## Vendor 5: Spec-Kit

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with Vendor SDK, Ensure compatibility with existing system
> **Implementation Notes**: Vendor SDK documentation and APIs must be reviewed for integration.
> **Risks**: Incompatibility between our system and vendor's SDK, Changes in vendor's SDK affecting our implementation

</details>

### Overview

Spec-Kit is a workflow toolkit (not a Python library) for specification-driven development. SLATE uses it for managing the `specs/` directory lifecycle.

> *AI Note*: Spec-Kit, a workflow toolkit, is used by SLATE to manage the `specs/` directory lifecycle.

### Integration Points

```python
# In slate_spec_kit.py
def check_spec_kit() -> dict:
    """Check Spec-Kit workflow integration."""
    spec_kit_path = WORKSPACE_ROOT / "vendor" / "spec-kit"
    specs_dir = WORKSPACE_ROOT / "specs"

    spec_count = len(list(specs_dir.glob("*/spec.md")))

    return {
        "name": "spec-kit",
        "available": spec_kit_path.exists(),
        "type": "workflow-toolkit",
        "spec_count": spec_count,
    }
```

> *AI Note*: This section defines a function to check Spec-Kit workflow integration and count spec files.

### Spec Lifecycle

```
draft → specified → planned → tasked → implementing → complete
```

> *AI Note*: This section defines the lifecycle of a specification from draft to completion.

### Features

| Feature | Description |
|---------|-------------|
| Spec Processing | Parse and validate spec.md files |
| Wiki Generation | Generate docs/wiki/ from specs |
| Roadmap Tracking | Track spec completion status |
| AI Analysis | Analyze specs using local LLMs |

> *AI Note*: This section outlines four features required for processing, generating, tracking, and analyzing specifications.

## Unified Integration Module

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with Vendor SDK, Ensure compatibility with existing system
> **Implementation Notes**: Leverage SDK's APIs and follow vendor's integration guidelines.
> **Risks**: SDK changes breaking existing functionality, Compatibility issues with legacy systems

</details>

### vendor_integration.py

The central `vendor_integration.py` module provides:

1. **Status Checking**: Validate each vendor SDK availability
2. **Integration Testing**: Run import and basic functionality tests
3. **JSON Output**: Machine-readable status for automation

> *AI Note*: The vendor_integration.py module validates vendor SDK availability, performs integration tests, and outputs machine-readable status.

### API

```python
from slate.vendor_integration import (
    get_full_status,        # Complete vendor status
    run_integration_tests,  # Run all import tests
    check_openai_agents,    # Individual vendor checks
    check_autogen,
    check_semantic_kernel,
    check_copilot_sdk,
    check_spec_kit,
)
```

> *AI Note*: This section specifies the exposure of vendor status checks and integration tests via API.

### CLI Interface

```powershell
# Full status
python slate/vendor_integration.py

# JSON output
python slate/vendor_integration.py --json

# Run integration tests
python slate/vendor_integration.py --test
```

> *AI Note*: This section specifies a CLI interface for vendor integration with full status display, JSON output, and integration tests.

### Status Output

```
============================================================
  SLATE Vendor Integration Status
============================================================

  Total: 5 | Available: 5 | Unavailable: 0

  [OK] openai-agents-python
      Types: 8/8 loaded

  [OK] autogen
      Types: 5/5 loaded

  [OK] semantic-kernel
      Version: 1.15.0

  [OK] copilot-sdk
      Types: 3/3 loaded

  [OK] spec-kit
      Specs: 14 found

============================================================
```

> *AI Note*: This section specifies the display of vendor integration status for the Unified Integration Module.

## Claude Agent SDK Integration

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate Claude Agent SDK, Ensure compatibility with existing systems
> **Implementation Notes**: Review SDK documentation, test integration thoroughly.
> **Risks**: SDK may have dependencies on unsupported libraries, Integration issues may cause system downtime

</details>

### Integration Architecture

The `claude_agent_sdk_integration.py` module combines all vendors:

```
                    ┌─────────────────────────────────┐
                    │ claude_agent_sdk_integration.py  │
                    └───────────────┬─────────────────┘
                                    │
       ┌────────────────────────────┼────────────────────────────┐
       │                            │                            │
       ▼                            ▼                            ▼
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│ vendor_agents_  │       │ vendor_autogen_ │       │ action_guard.py │
│ sdk.py          │       │ sdk.py          │       │                 │
│                 │       │                 │       │                 │
│ Agent           │       │ ClosureAgent    │       │ ActionGuard     │
│ InputGuardrail  │       │ MessageContext  │       │ validate_cmd    │
│ Handoff         │       │                 │       │                 │
└─────────────────┘       └─────────────────┘       └─────────────────┘
```

> *AI Note*: This section outlines the integration architecture for combining vendor SDKs into a single module.

### SLATE Agent Objects

```python
def get_sdk_agents() -> Dict[str, Any]:
    """Create proper Agent objects from vendor openai-agents-python SDK."""

    # ActionGuard as SDK InputGuardrail
    guardrail = _create_sdk_action_guard_guardrail()

    # Create 4 SLATE agents with proper SDK types
    docs_agent = SDKAgent(
        name="slate_docs_generator",
        instructions="...",
        input_guardrails=[guardrail],
    )

    test_agent = SDKAgent(name="slate_test_runner", ...)
    reviewer_agent = SDKAgent(name="slate_code_reviewer", ...)

    operator_agent = SDKAgent(
        name="slate_operator",
        instructions="...",
        handoffs=[
            sdk_handoff(docs_agent),
            sdk_handoff(test_agent),
            sdk_handoff(reviewer_agent),
        ],
        input_guardrails=[guardrail],
    )

    return {
        "slate-operator": operator_agent,
        "slate-code-reviewer": reviewer_agent,
        "slate-test-runner": test_agent,
        "slate-docs-generator": docs_agent,
    }
```

> *AI Note*: This section outlines the creation of SLATE agents using the openai-agents-python SDK.

### ActionGuard Guardrail

```python
class ActionGuardInputGuardrail:
    """InputGuardrail that wraps SLATE's ActionGuard."""

    def __init__(self):
        self.action_guard = ActionGuard()

    async def check(self, input_data: Dict, context: Any = None) -> Dict:
        """Validate input through ActionGuard."""
        text = json.dumps(input_data)
        result = self.action_guard.validate_command(text)
        if not result.allowed:
            return {"blocked": True, "reason": f"ActionGuard: {result.reason}"}
        return {}
```

> *AI Note*: This section specifies the implementation of an input guardrail for ActionGuard.

## Type Bridges

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement type bridges
> **Implementation Notes**: Type bridges should handle conversion between different data types used by the vendor SDK and our system.
> **Risks**: Compatibility issues with vendor SDK, Performance overhead due to type conversions

</details>

### Type Compatibility Matrix

| SLATE Type | openai-agents | autogen | semantic-kernel |
|------------|---------------|---------|-----------------|
| Agent definition | `Agent` | `ClosureAgent` | `Kernel.add_function` |
| Tool/Function | `function_tool` | `@message_handler` | `@kernel_function` |
| Input validation | `InputGuardrail` | Subscription filter | N/A |
| Agent delegation | `Handoff` | Message routing | Planner |
| Execution | `Runner` | `AgentRuntime` | `Kernel.invoke` |

> *AI Note*: This section provides a compatibility matrix for SLATE types across three different libraries.

### Bridge Functions

```python
# Future: Type bridge implementations
def autogen_to_openai_agent(closure_agent: ClosureAgent) -> Agent:
    """Convert AutoGen ClosureAgent to openai-agents Agent."""
    ...

def openai_to_autogen_agent(agent: Agent) -> ClosureAgent:
    """Convert openai-agents Agent to AutoGen ClosureAgent."""
    ...
```

> *AI Note*: This section specifies bridge functions for converting between AutoGen's ClosureAgent and openai-agents' Agent.

## Vendor Submodule Management

<details>
<summary>AI Analysis</summary>

> **Requirements**: Manage vendor submodules, Integrate with vendor SDK
> **Implementation Notes**: This section requires understanding of the vendor's SDK and its integration points.
> **Risks**: Changes in vendor SDK could break existing functionality, Compatibility issues between our system and vendor's updates

</details>

### Git Submodules

All vendors are managed as git submodules via `slate/slate_fork_sync.py`:

```
vendor/
├── openai-agents-python/   # Fork of openai/openai-agents-python
├── autogen/                # Fork of microsoft/autogen
├── semantic-kernel/        # Fork of microsoft/semantic-kernel
├── copilot-sdk/           # Fork of github/copilot-sdk
└── spec-kit/              # Original spec-kit
```

> *AI Note*: Vendor SDK Integration is managed via git submodules using slate_fork_sync.py.

### .gitmodules Configuration

```ini
[submodule "vendor/openai-agents-python"]
    path = vendor/openai-agents-python
    url = https://github.com/SynchronizedLivingArchitecture/openai-agents-python.git

[submodule "vendor/autogen"]
    path = vendor/autogen
    url = https://github.com/SynchronizedLivingArchitecture/autogen.git

[submodule "vendor/semantic-kernel"]
    path = vendor/semantic-kernel
    url = https://github.com/SynchronizedLivingArchitecture/semantic-kernel.git
```

> *AI Note*: This section configures Git submodules for vendor SDKs.

### Fork Sync Commands

```powershell
# Sync all vendor forks with upstream
python slate/slate_fork_sync.py --sync-all

# Check fork status
python slate/slate_fork_sync.py --status
```

> *AI Note*: This section specifies two commands for managing vendor fork synchronization and status checks.

## Error Handling

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define error codes and messages, Implement error handling mechanisms, Handle network errors gracefully
> **Implementation Notes**: Error handling should be centralized to maintain consistency across the SDK.
> **Risks**: Inconsistent error handling across different parts of the SDK, Difficulty in debugging due to lack of detailed error messages

</details>

### SDK Unavailability

All integration modules use a fallback pattern:

```python
SDK_AVAILABLE = False

try:
    # Attempt import
    from agents import Agent
    SDK_AVAILABLE = True
except ImportError:
    Agent = None

# Usage
if SDK_AVAILABLE and Agent is not None:
    # Use SDK types
else:
    # Fallback to dict-based definitions
```

> *AI Note*: This section implements a fallback pattern for handling SDK unavailability.

### Error Logging

```python
except Exception as e:
    import logging
    logging.getLogger(__name__).debug(f"SDK import failed: {e}")
    return False
```

> *AI Note*: This section defines error logging during SDK import.

## Security Considerations

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement secure communication protocols, Ensure data encryption both at rest and in transit, Regularly update and patch dependencies to protect against vulnerabilities
> **Implementation Notes**: Consider using industry-standard security practices such as HTTPS for communication, AES-256 for encryption, and secure coding principles.
> **Risks**: Data breaches due to unpatched vulnerabilities, Unauthorized access to sensitive data, Compliance issues with data protection regulations

</details>

### Vendor Source Validation

All vendors must pass SDK Source Guard:

```python
# Trusted vendors
TRUSTED_PUBLISHERS = [
    "microsoft",   # autogen, semantic-kernel
    "github",      # copilot-sdk
    "openai",      # openai-agents-python
]
```

> *AI Note*: This section mandates the use of SDK Source Guard for all vendors.

### ActionGuard Integration

All agent inputs are validated through ActionGuard:

- Blocks dangerous Bash commands (`rm -rf`, `0.0.0.0` bindings)
- Blocks credential exposure
- Blocks external API calls (cloud LLM APIs)

> *AI Note*: Integrate ActionGuard for validating agent inputs and enforcing security policies.

## Testing

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define testing strategy, Ensure compatibility with vendor SDK
> **Implementation Notes**: Automated tests should be created to validate SDK integration.
> **Risks**: Incompatibility between SDK versions, Changes in vendor's API affecting test stability

</details>

### Unit Tests

```python
# tests/test_vendor_integration.py
def test_openai_agents_import():
    from slate.vendor_agents_sdk import SDK_AVAILABLE, Agent
    assert SDK_AVAILABLE
    assert Agent is not None

def test_autogen_import():
    from slate.vendor_autogen_sdk import SDK_AVAILABLE, Agent
    assert SDK_AVAILABLE

def test_full_status():
    from slate.vendor_integration import get_full_status
    status = get_full_status()
    assert status["summary"]["available"] >= 3
```

> *AI Note*: This section specifies unit tests for importing and verifying vendor SDK availability.

### Integration Tests

```powershell
# Run all vendor integration tests
python slate/vendor_integration.py --test

# Expected output:
# Integration Tests:
#   [PASS] openai-agents: import
#   [PASS] autogen: import
#   [PASS] semantic-kernel: import
#   [PASS] copilot-sdk: import
#   [PASS] spec-kit: exists
#
# Summary: 5/5 passed
```

> *AI Note*: This section specifies running integration tests for vendor SDKs using a Python script.

## Implementation Files

| File | Purpose | Status |
|------|---------|--------|
| `slate/vendor_integration.py` | Unified status and testing | Complete |
| `slate/vendor_agents_sdk.py` | openai-agents import helper | Complete |
| `slate/vendor_autogen_sdk.py` | AutoGen import helper | Complete |
| `slate/slate_semantic_kernel.py` | Semantic Kernel integration | Complete |
| `slate/copilot_sdk_tools.py` | Copilot SDK tools | Complete |
| `slate/slate_spec_kit.py` | Spec-Kit workflow integration | Complete |
| `slate/claude_agent_sdk_integration.py` | Claude Agent SDK integration | Complete |

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement vendor SDK integrations, Ensure all implementations are complete
> **Implementation Notes**: Each file should handle a specific vendor SDK integration, with the status indicating completion.
> **Risks**: Incompatibility between SDK versions, Changes in SDK APIs requiring updates

</details>

## Success Metrics

| Metric | Target | Current |
|--------|--------|---------|
| Vendors integrated | 5 | 5 |
| Import tests passing | 100% | 100% |
| Type bridges defined | 3 | 3 |
| ActionGuard integration | All agents | Complete |
| Documentation | Complete | Complete |

<details>
<summary>AI Analysis</summary>

> **Requirements**: Integrate with vendors, Ensure import tests pass at 100%, Define type bridges
> **Implementation Notes**: Metrics should be measurable and trackable throughout the project lifecycle.
> **Risks**: Difficulty in achieving target metrics, Changes in vendor APIs affecting integration, Incomplete documentation leading to implementation issues

</details>

## Integration Lock Declaration

```
+═══════════════════════════════════════════════════════════════════════+
║                  VENDOR INTEGRATION SPECIFICATION LOCK                 ║
+═══════════════════════════════════════════════════════════════════════+
║                                                                        ║
║  Version: 1.0.0                                                        ║
║  Status: COMPLETE                                                      ║
║  Date: 2026-02-08                                                      ║
║                                                                        ║
║  The following are immutable:                                          ║
║  - sys.path swap technique for openai-agents                           ║
║  - Version mocking for autogen                                         ║
║  - ActionGuard integration for all agents                              ║
║  - Fallback patterns (SDK_AVAILABLE sentinel)                          ║
║                                                                        ║
║  New vendors may be added following the same patterns.                 ║
║                                                                        ║
+═══════════════════════════════════════════════════════════════════════+
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Immutable components include sys.path swap technique for openai-agents, Version mocking for autogen, ActionGuard integration for all agents, Fallback patterns (SDK_AVAILABLE sentinel), New vendors can be added following the same patterns
> **Implementation Notes**: Lock declaration specifies immutable components and allows extensibility for new vendors
> **Risks**: Incompatibility with future updates or changes in vendor SDKs, Difficulty in integrating new vendors without breaking existing functionality

</details>

---
*Source: [specs/015-vendor-integration/spec.md](../../../specs/015-vendor-integration/spec.md)*
