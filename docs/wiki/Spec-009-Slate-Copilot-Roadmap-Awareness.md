# Specification: @slate Copilot Participant Roadmap Awareness
<!-- Auto-generated from specs/009-slate-copilot-roadmap-awareness/spec.md -->
<!-- Generated: 2026-02-11T06:17:38.255654+00:00 -->

| Property | Value |
|----------|-------|
| **Spec Id** | 009-slate-copilot-roadmap-awareness |
| **Status** | completed |
| **Created** | 2026-02-07 |
| **Author** | Claude Opus 4.5 |

## Contents

- [Overview](#overview)
- [Goals](#goals)
- [Architecture](#architecture)
  - [New Tools Added (5)](#new-tools-added-5)
  - [New Commands Added (6)](#new-commands-added-6)
- [Development Cycle Integration](#development-cycle-integration)
  - [Stage-Specific Guidance](#stage-specific-guidance)
- [Token Optimization](#token-optimization)
  - [Plan Context Tool](#plan-context-tool)
- [Spec Alignment](#spec-alignment)
  - [Connected Specifications](#connected-specifications)
  - [Control Board Integration](#control-board-integration)
- [Files Modified](#files-modified)
  - [TypeScript (VSCode Extension)](#typescript-vscode-extension)
  - [Python (Backend)](#python-backend)
- [API Endpoints](#api-endpoints)
- [Follow-up Buttons](#follow-up-buttons)
- [Success Metrics](#success-metrics)
- [Testing](#testing)

---

## Overview

Enhance the @slate VSCode chat participant to have full SLATE system awareness, keeping development roadmap/plan aligned, guiding Copilot's code writes, executing workflows, and reducing token costs.

<details>
<summary>AI Analysis</summary>

> **Requirements**: Enhance VSCode chat participant to have full SLATE system awareness, Align development roadmap/plan, Guide Copilot's code writes
> **Implementation Notes**: This will require integrating with the SLATE system, updating the VSCode extension logic, and potentially adjusting Copilot's behavior.
> **Risks**: Integration issues with SLATE system, Potential performance impacts due to additional processing, Changes in Copilot's behavior may affect user experience

</details>

## Goals

1. **Roadmap Awareness** - Know current dev stage, active specs, and task queue
2. **Code Guidance** - Stage-specific coding patterns and recommendations
3. **Token Optimization** - Compressed context for efficient LLM usage
4. **Workflow Execution** - Full integration with SLATE's 8-layer ecosystem
5. **Spec Alignment** - All code suggestions match roadmap requirements

<details>
<summary>AI Analysis</summary>

> **Requirements**: Track current development stage, active specifications, and task queue, Provide stage-specific coding patterns and recommendations, Implement compressed context for efficient LLM usage
> **Implementation Notes**: Will require integration with existing systems for tracking development stages and task queues. Coding patterns may need to be defined or sourced from relevant teams.
> **Risks**: Inaccurate or incomplete data in tracking systems, Compatibility issues with SLATE's 8-layer ecosystem, Complexity in aligning code suggestions with roadmap requirements

</details>

## Architecture

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define architecture for Copilot participant roadmap awareness
> **Implementation Notes**: Design should consider real-time updates and scalability
> **Risks**: Complexity in handling real-time data, Scalability challenges with increased user base

</details>

### New Tools Added (5)

| Tool | Purpose | Maps To |
|------|---------|---------|
| `slate_devCycle` | Development cycle state machine | Dev Cycle Engine |
| `slate_specKit` | Spec processing and wiki generation | Spec-Kit |
| `slate_learningProgress` | XP, achievements, learning paths | Interactive Tutor |
| `slate_planContext` | **TOKEN SAVER** - compressed context | All systems |
| `slate_codeGuidance` | Stage-aware code recommendations | Dev Cycle + Specs |

> *AI Note*: This section introduces five new tools that enhance the functionality of the Slate Copilot Participant Roadmap Awareness system.

### New Commands Added (6)

| Command | Layer | Description |
|---------|-------|-------------|
| `/roadmap` | Roadmap | View dev stage, specs, tasks |
| `/stage` | Dev Cycle | View/change development stage |
| `/guidance` | Code | Stage-specific coding patterns |
| `/context` | Tokens | Compressed context summary |
| `/specs` | Specs | Process specs, run AI analysis |
| `/learn` | Learning | Track progress and achievements |

> *AI Note*: This section introduces six new commands for various functionalities within the system.

## Development Cycle Integration

```
┌─────────────────────────────────────────────────────────────┐
│                    @slate Participant                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │  PLAN    │→│  CODE    │→│  TEST    │→│  DEPLOY  │→    │
│  │ guidance │  │ guidance │  │ guidance │  │ guidance │    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘    │
│       │             │             │             │           │
│       └─────────────┴─────────────┴─────────────┘           │
│                           │                                  │
│                    FEEDBACK guidance                        │
└─────────────────────────────────────────────────────────────┘
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Define clear phases for the development cycle, Implement guidance for each phase (PLAN, CODE, TEST, DEPLOY), Include feedback loop after deployment
> **Implementation Notes**: Use a flowchart or diagram to illustrate the process flow.
> **Risks**: Misinterpretation of guidance in each phase, Inconsistency in feedback implementation across teams

</details>

### Stage-Specific Guidance

| Stage | Focus | Code Patterns |
|-------|-------|---------------|
| PLAN | Architecture | Interface design, specs, requirements |
| CODE | Implementation | Type hints, docstrings, minimal changes |
| TEST | Validation | pytest, 50%+ coverage, descriptive names |
| DEPLOY | CI/CD | GitHub Actions, runner checks, docs |
| FEEDBACK | Review | Discussions, achievements, patterns |

> *AI Note*: This section outlines the process for each stage of development.

## Token Optimization

<details>
<summary>AI Analysis</summary>

> **Requirements**: Optimize token usage, Implement participant roadmap awareness
> **Implementation Notes**: Leverage token pooling, compression techniques and efficient parsing algorithms.
> **Risks**: Increased complexity may impact performance, Compatibility issues with existing systems

</details>

### Plan Context Tool

The `slate_planContext` tool returns a single-line compressed summary:

```
STAGE: CODE | Iteration: v0.1.0 | Cycle: 0
TASKS: 5 pending, 1 in-progress
SPECS: 005-monochrome-theme, 006-natural-theme, 007-design-system, 008-guided-experience
DIRECTIVE: Implement features. Follow existing patterns.
```

This saves ~500+ tokens compared to fetching full state from each subsystem.

> *AI Note*: Develop a token-saving context summary tool named `slate_planContext`.

## Spec Alignment

<details>
<summary>AI Analysis</summary>

> **Requirements**: Align spec with Copilot Participant Roadmap Awareness
> **Implementation Notes**: Review and update existing specification to reflect Copilot Participant Roadmap Awareness.
> **Risks**: Inconsistencies between old and new specifications, Delay in aligning due to other priorities

</details>

### Connected Specifications

| Spec | Alignment |
|------|-----------|
| 005-monochrome-theme | Colors used in Control Board |
| 006-natural-theme-system | Theme slider integration |
| 007-slate-design-system | M3 tokens, starburst logo |
| 008-slate-guided-experience | Guided mode + AI narration |

> *AI Note*: Align and integrate specified designs into the system.

### Control Board Integration

The VSCode SLATE Control Board now includes:
- Mini dev cycle ring (matches 007 design tokens)
- Learning mode toggle with XP display
- Stage transition buttons
- Real-time WebSocket updates

> *AI Note*: Integrate new features into VSCode SLATE Control Board as specified.

## Files Modified

<details>
<summary>AI Analysis</summary>

> **Requirements**: Track files modified by participants
> **Implementation Notes**: Need to implement file change detection and logging.
> **Risks**: Performance impact on large projects, False positives/negatives due to external factors (e.g., OS caching)

</details>

### TypeScript (VSCode Extension)

| File | Changes |
|------|---------|
| `plugins/slate-copilot/src/tools.ts` | +5 new tools, extended state interface |
| `plugins/slate-copilot/src/slateParticipant.ts` | +6 commands, roadmap-aware system prompt |
| `plugins/slate-copilot/src/slateControlBoardView.ts` | Mini ring, learning toggle |

> *AI Note*: Update TypeScript extension with new tools, commands, and features as per the completed specification.

### Python (Backend)

| File | Changes |
|------|---------|
| `slate/dev_cycle_engine.py` | --activities, --reason CLI args |
| `slate/interactive_tutor.py` | --next CLI arg |
| `slate/slate_spec_kit.py` | --list, --roadmap, --brief CLI args |

> *AI Note*: Update specified Python scripts to incorporate new CLI arguments.

## API Endpoints

All endpoints from `interactive_api.py` are available:

| Prefix | Description |
|--------|-------------|
| `/api/interactive/*` | Learning paths, progress, achievements |
| `/api/devcycle/*` | Stage management, activities, visualization |
| `/api/feedback/*` | Tool events, patterns, insights |
| `/api/github/*` | GitHub achievements tracking |
| `/api/interactive-status` | Combined system status |

<details>
<summary>AI Analysis</summary>

> **Requirements**: Exposure of API endpoints from `interactive_api.py`, Endpoints include `/api/interactive/*`, `/api/devcycle/*`, `/api/feedback/*`, `/api/github/*`, and `/api/interactive-status`
> **Implementation Notes**: Each endpoint should be properly documented with its functionality and expected responses.
> **Risks**: Inconsistent behavior across different endpoints, Security vulnerabilities if not properly authenticated and authorized

</details>

## Follow-up Buttons

The participant provides 5 state-aware follow-up buttons:

1. **Roadmap Alignment** - Stage-specific guidance (priority)
2. **System Operations** - Deploy/run protocol based on service state
3. **Work Execution** - Execute tasks or view roadmap
4. **Diagnostics** - Deep diagnose all layers
5. **Context/Hardware** - Token-optimized context or GPU config

<details>
<summary>AI Analysis</summary>

> **Requirements**: Implement 5 state-aware follow-up buttons, Prioritize 'Roadmap Alignment' button
> **Implementation Notes**: Buttons should update their state based on context and user interactions.
> **Risks**: Complexity in managing state awareness for each button, Potential performance issues with deep diagnostics

</details>

## Success Metrics

1. **Tool Count**: 26 tools (up from 21)
2. **Command Count**: 18 commands (up from 12)
3. **Token Savings**: ~40% reduction via planContext
4. **Roadmap Adherence**: 100% stage-aware code suggestions
5. **Spec Coverage**: All 4 active specs integrated

<details>
<summary>AI Analysis</summary>

> **Requirements**: Track and report tool count, Track and report command count, Measure token savings
> **Implementation Notes**: Implement metrics tracking system, integrate with existing tools and commands.
> **Risks**: Inaccurate or incomplete tool/command tracking, Difficulty in measuring token savings precisely, Changes in roadmap affecting code suggestions

</details>

## Testing

```bash
# Compile TypeScript
cd plugins/slate-copilot && npm run compile

# Test Python CLI
python slate/dev_cycle_engine.py --status --json
python slate/interactive_tutor.py --status --json
python slate/slate_spec_kit.py --list

# Test @slate commands in VSCode
@slate /help
@slate /roadmap
@slate /context
@slate /guidance
```

<details>
<summary>AI Analysis</summary>

> **Requirements**: Compile TypeScript, Test Python CLI for slate/dev_cycle_engine.py, interactive_tutor.py, and slate_spec_kit.py, Test @slate commands in VSCode
> **Implementation Notes**: Ensure all scripts are executable and dependencies are installed.
> **Risks**: Incompatibility between TypeScript versions, Python script execution failures due to environment issues or missing dependencies, VSCode extension compatibility problems

</details>

---
*Source: [specs/009-slate-copilot-roadmap-awareness/spec.md](../../../specs/009-slate-copilot-roadmap-awareness/spec.md)*
