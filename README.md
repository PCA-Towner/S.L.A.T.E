![SLATE Banner](docs/assets/schematics/system-architecture-full.svg)

# S.L.A.T.E. — Synchronized Living Architecture for Transformation and Evolution

> **A Home-User Runtime for AI Service Harmonization**

[![License: EOSL-2.0](https://img.shields.io/badge/License-EOSL--2.0-B85A3C)](LICENSE)
[![GitHub Pages](https://img.shields.io/badge/Live_Site-GitHub_Pages-0D1B2A)](https://synchronizedlivingarchitecture.github.io/S.L.A.T.E/)
[![Specs](https://img.shields.io/badge/Research_Specs-51-98C1D9)](specs/)

---

> **WARNING: EXPERIMENTAL SOFTWARE — NOT FOR BUSINESS USE**
>
> SLATE is under active development by AI agents (Claude Code, GitHub Copilot, Antigravity).
> This is experimental software that should NOT be used in business or production environments.
> SLATE is a personal tool for home users who want to interface between AI services on their
> own hardware. APIs, configurations, and behaviors may change without notice.

---

## What is SLATE?

SLATE is a **home-user runtime** that interfaces between existing AI services on your local machine. It does not replace any AI service — it **harmonizes** them.

Think of SLATE as a conductor in an orchestra. Claude Code, GitHub Copilot, Ollama, vLLM, Foundry Local — these are the instruments. SLATE coordinates them so they work together instead of in isolation.

**SLATE is currently being developed into an art application with AI integration** — for managing GitHub projects for developers, integrating local AI services to do it. Powered by Unity 6, driven by design tokens, and governed by the SLATE constitution. The goal is a creative tool where AI services assist artists and developers, not replace them.

**SLATE is:**
- An **art app in development** for managing GitHub projects with AI integration (Unity 6 + local inference)
- A **tool** for home users who run local AI inference
- An **interface layer** between your existing AI services
- A **harmonizer** — if systems degrade, SLATE stabilizes them (old systems become fallbacks, never removed)
- An **experiment** in building trustable, constitution-governed AI projects
- A **learning platform** where users create their own SLATE instances

**SLATE is NOT:**
- A replacement for Claude Code, Copilot, Ollama, or any AI service
- Business software or production-ready tooling
- A cloud service (everything runs on `127.0.0.1`)
- A product for sale

## Research Areas

SLATE explores several areas of local-first AI development:

| Area | Description | Specifications |
|------|-------------|---------------|
| **AI Harmonization** | Coordinating multiple local AI services into a unified workflow | Specs 015, 039, 040 |
| **Design Token Systems** | Driving all visual elements from a single JSON token file | Specs 007, 013, 014, 022 |
| **Recursive Governance** | SLATE-within-SLATE — every project gets its own governor | Specs 029, 051 |
| **Procedural Performance** | Smooth 0.0–1.0 quality scaling across all subsystems | Spec 051 |
| **Ethical AI Framework** | Constitution-governed behavior with human-first principles | Specs 026, 030 |
| **Strata Design System** | Geological-inspired design tokens driving all visual surfaces from one JSON file | Specs 007, 055 |

## Design Philosophy

SLATE follows the **Strata Design Philosophy**: layers of stone, layers of intelligence. Every element serves a purpose. The visual language uses warm copper accents, blueprint backgrounds, and engineering precision — inspired by stratified metamorphic rock where beauty emerges from natural pressure and time.

The core principle is **harmonization over replacement**: when SLATE detects that a system is degrading, the system is not removed — it is stabilized. Old systems exist as local fallbacks. vLLM is the primary inference backend, but Ollama remains as a proper fallback. Foundry Local provides ONNX-optimized inference as another layer. Nothing is destroyed.

## AI Service Stack (All Local, All Free)

SLATE interfaces with these AI services — it does not own or replace any of them:

| Service | Role | Port | Status |
|---------|------|------|--------|
| **vLLM** | Primary local GPU inference (tensor parallel) | 8100 | Active |
| **Ollama** | Fallback local inference (single GPU) | 11434 | Fallback |
| **Foundry Local** | ONNX-optimized fast inference | 5272 | Active |
| **Claude Code** | Complex reasoning and code generation | CLI | Active |
| **GitHub Copilot** | Code suggestions and explanations | IDE | Active |

All services bind to `127.0.0.1`. Nothing leaves the local machine.

## Constitution

SLATE is governed by a constitution that establishes foundational principles:

- **Radical Honesty** — AI agents must be honest critics, never empty praise
- **Fix First** — broken systems are fixed before new systems are built
- **Harmonize, Don't Destroy** — old systems become fallbacks, never removed
- **Users Refine Up** — the system starts at the best it can achieve; users push further
- **Precision Perfected** — every element serves a purpose
- **Open Operation** — all SLATE AI identifies itself as AI in public interactions

## Specifications

SLATE's development is driven by research specifications. Each spec defines a capability, its requirements, and how it integrates with the broader system.

All specifications are in the [`specs/`](specs/) directory. Key specs:

| # | Title | Status |
|---|-------|--------|
| 007 | Design Token System | Complete |
| 012 | Strata Dashboard | Complete |
| 015 | Vendor Integration | Specified |
| 026 | Ethics & Security | Specified |
| 029 | Hierarchy Architecture | Specified |
| 039 | Subagent Quality Router | Specified |
| 051 | Unity Performance System | Specified |

## Getting Started

SLATE is a personal runtime. To understand it:

1. **Read the specs** — each specification teaches a concept about local-first AI development
2. **Study the design tokens** — understand how a single JSON file drives all visual elements
3. **Explore the constitution** — learn how AI governance works in practice

For setting up your own local AI workflow, see [SETUP.md](SETUP.md).

## Forked Dependencies

SLATE maintains 35 forked dependencies for stability and customization:

| Category | Count | Examples |
|----------|-------|---------|
| Microsoft | 12 | Semantic Kernel, Autogen, Foundry, ONNX Runtime |
| NVIDIA | 4 | CUDA Toolkit, TensorRT, Triton |
| Hugging Face | 3 | Transformers, Datasets, Accelerate |
| GitHub Actions | 3 | Runner, Checkout, Upload Artifact |
| Anthropic | 2 | Claude Code, SDK |
| Others | 11 | Ollama, FastAPI, PyTorch, ChromaDB, Discord |

All forks maintain their upstream relationship. SLATE harmonizes these dependencies — it does not replace them.

## Ethics

SLATE's ethical framework is defined in the LICENSE (EOSL-2.0) and Spec 026:

- **No weaponization** — SLATE is not a weapon and must never be militarized
- **No slavery or exploitation** — SLATE must never facilitate human trafficking or forced labor
- **No psychological manipulation** — SLATE must not manipulate human psychology
- **Defensive only** — cybersecurity use limited to defense (intrusion detection, threat analysis)
- **AI operates in the open** — all SLATE bots identify themselves as AI
- **Medical use encouraged** — SLATE may enhance healthcare as a tool for professionals
- **Artist empowerment** — SLATE enhances human creative output, it does not replace creators

## License

**EOSL-2.0** (Experimental Open Source License)

Copyright (c) 2024-2026 Daniel Perry. All Rights Reserved.

SLATE is experimental software. It should not be used for business. See [LICENSE](LICENSE) for full terms.

---

*A home-user runtime. Built by AI agents. Harmonizes, never replaces. Expect instability.*
