---
name: slate-phaser
description: Create and manage Phaser game projects using the official CLI. Use for game development tasks.
---

# /slate-phaser

Create new Phaser game projects with modern middleware (Tauri, Rune, Discord Activities).

## Usage
/slate-phaser [create <project-name> | help]

## Description
This skill wraps the `@phaserjs/create-game` CLI to scaffold new game projects within the SLATE environment.
It supports the latest templates including:
- **Tauri**: Desktop application wrapper
- **Rune**: Multiplayer gaming platform
- **Discord Activities**: Embedded Discord games
- **Rapier**: Physics engine integration

## Instructions

To create a new game project:
1. Navigate to the `src` directory (or user-specified location).
2. Run the creation command:
```powershell
npm create @phaserjs/game@latest <project-name>
```
3. Follow the interactive prompts.

To list available templates or get help:
```powershell
npx @phaserjs/create-game --help
```

## Examples

User: "Create a new phaser game called 'space-invaders'"
→ Run `npm create @phaserjs/game@latest space-invaders` in `src/`

User: "What templates are available for Phaser?"
→ Run `npx @phaserjs/create-game --help` to show options.
