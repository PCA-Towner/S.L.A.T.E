# Spec 028 — Project Dragon: Spec-Kit Adventure Game
<!-- Auto-generated from specs/028-project-dragon-game/spec.md -->
<!-- Generated: 2026-02-10T06:47:52.501746+00:00 -->

## Contents

- [Status: DRAFT](#status-draft)
- [1. Overview](#1-overview)
  - [Key Features](#key-features)
- [2. Narrative & Setting](#2-narrative-setting)
- [3. Gameplay Systems](#3-gameplay-systems)
  - [3.1 The Engine (2.5D Scroller)](#31-the-engine-25d-scroller)
  - [3.2 Skill Trees](#32-skill-trees)
  - [3.3 AI Integration](#33-ai-integration)
- [4. Technical Architecture](#4-technical-architecture)
  - [4.1 Tech Stack](#41-tech-stack)
  - [4.2 Spec-Kit Workflow](#42-spec-kit-workflow)
- [5. User Interface (UI)](#5-user-interface-ui)
- [6. Implementation Plan](#6-implementation-plan)

---

## Status: DRAFT

## 1. Overview

Project Dragon is a browser-based, AI-enabled adventure game designed to demonstrate the power of **Spec-Kit** as a development pipeline and **SLATE's** permission-based AI workflows. It serves as a tangible token of progression for the SLATE ecosystem, playable directly from the GitHub brochure site.

### Key Features

- **Genre**: 2.5D Dungeon Scroller / Choose Your Own Adventure (CYOA)
- **Theme**: Slay the Dragon that destroyed your village.
- **Tone**: "Classic Trope" but with high-stakes permadeath.
- **Art Style**: 8-bit Da Vinci / Turner (atmospheric, sketch-like, pixelated).
- **Core Mechanics**: 
    - Linear progression with narrative choices.
    - Skill Trees based on **Chemistry** and **Engineering** (magic/weapons).
    - Permadeath (Roguelike elements).
    - AI-generated cutscene flashes and character interactions.
- **Integration**:
    - Built using **Spec-Kit** workflows.
    - UI/UX mirrors the "Watchmaker" / "Blueprint" aesthetic of SLATE.
    - Demonstrates AI permissions (game actions triggered by AI agents with specific roles).

## 2. Narrative & Setting

> *The village is ash. The Dragon sleeps in the deep geared vaults below. You are the Engineer-Alchemist who will wake it... and end it.*

The world is a blend of Renaissance engineering (Da Vinci) and atmospheric turmoil (Turner). The "dungeon" is a mechanical/alchemical construct.
The story is linear but branching in resolution. Death is final, resetting the timeline.

## 3. Gameplay Systems

### 3.1 The Engine (2.5D Scroller)

- **Perspective**: Side-scrolling 2.5D with parallax layers.
- **Movement**: Linear layout with "stops" for encounters/choices.
- **Combat**: Turn-based or Real-time tactical (Engineering/Chemistry based).
    - *Chemistry*: Mixing potions/bomb types (e.g., Oxidizers + Fuel).
    - *Engineering*: Building traps, turrets, or upgrading gear.

### 3.2 Skill Trees

Start as a novice. Unlock nodes on a "Blueprint" skill tree.
- **Chemistry Branch**: Elemental reactions, buffs, explosives.
- **Engineering Branch**: Mechanical aids, weapon upgrades, defensive structures.

### 3.3 AI Integration

- **Narrative AI**: Generates flavor text for encounters based on player stats.
- **Visual AI**: Generates "cutscene flashes" (static images/gifs) for critical moments (deaths, boss reveals) using the *generate_image* tool style (simulated or pre-generated).
- **Permissions**: The game simulates AI agents helping the player.
    - *Advisor (Tier 1)*: Suggests potion recipes.
    - *Architect (Tier 4)*: Can restructure the dungeon (unlock shortcuts).

## 4. Technical Architecture

### 4.1 Tech Stack

- **Frontend**: HTML5 Canvas + Vanilla JavaScript (no heavy frameworks).
- **State Management**: Simple state machine for game loop.
- **Assets**: CSS/Canvas drawing for "Blueprint" UI. AI-generated sprites/backgrounds.
- **Distribution**: Hosted on GitHub Pages (`docs/pages/dragon`).

### 4.2 Spec-Kit Workflow

This game is built *by* Spec-Kit.
1.  **Spec**: This document defines the target.
2.  **Plan**: `implementation_plan.md` defines the steps.
3.  **Build**: Agent follows plan, updating the spec as mechanics evolve.
4.  **Verify**: Playable prototype on the brochure site.

## 5. User Interface (UI)

The UI is "Locked" to the Spec-Kit theme:
- **Fonts**: Monospace / Technical.
- **Colors**: Blueprint Blue, Parchment White, Ink Black.
- **Elements**: Gears, grids, technical callouts.
- **Feedback**: Damage numbers are "calculations", health is "integrity".

## 6. Implementation Plan

See `implementation_plan.md` for detailed breakdown of:
- Phase 1: Prototype Engine
- Phase 2: Skill Tree Implementation
- Phase 3: Content & AI Integration
- Phase 4: Polish & Deploy

---
*Source: [specs/028-project-dragon-game/spec.md](../../../specs/028-project-dragon-game/spec.md)*
