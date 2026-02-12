---
description: Workflow for creating and setting up a new Phaser game project
---

# Create New Phaser Game Project

This workflow guides you through creating a new game using the Phaser CLI and setting up the development environment.

1. Navigate to the source directory
   ```powershell
   cd src
   ```

2. Run the Phaser creation CLI (replace <PROJECT_NAME> with your game name)
   ```powershell
   npm create @phaserjs/game@latest <PROJECT_NAME>
   ```

3. Enter the project directory
   ```powershell
   cd <PROJECT_NAME>
   ```

4. Install dependencies
   // turbo
   ```powershell
   npm install
   ```

5. Start the development server to verify setup
   ```powershell
   npm run dev
   ```
