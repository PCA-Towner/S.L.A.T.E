/**
 * Project Dragon - Main Entry Point
 */

document.addEventListener('DOMContentLoaded', () => {
    // 1. UI Elements (Defined first for callbacks)
    const ui = {
        startScreen: document.getElementById('startScreen'),
        hud: document.getElementById('hud'),
        skillTree: document.getElementById('skillTree'),
        gameOverScreen: document.getElementById('gameOverScreen'),

        startBtn: document.getElementById('startBtn'),
        restartBtn: document.getElementById('restartBtn'),
        closeSkillsBtn: document.getElementById('closeSkillsBtn'),
        unlockBtn: document.getElementById('unlockBtn'),

        healthBar: document.querySelector('.bar.health'),
        gameLog: document.getElementById('gameLog'),

        skillTitle: document.getElementById('skillTitle'),
        skillDesc: document.getElementById('skillDesc')
    };

    function log(msg) {
        const div = document.createElement('div');
        div.className = 'log-entry';
        div.innerText = `> ${msg}`;
        ui.gameLog.appendChild(div);
        ui.gameLog.scrollTop = ui.gameLog.scrollHeight;
    }

    // 2. Setup Canvas & Systems
    const canvas = document.getElementById('gameCanvas');
    const renderer = new ProjectDragonRenderer(canvas);

    const systems = new ProjectDragonSystems({
        onDeath: () => {
            log("CRITICAL: VITAL SIGNS LOST");
            ui.hud.classList.add('hidden');
            ui.gameOverScreen.classList.remove('hidden');
            ui.gameOverScreen.classList.add('active');
        },
        onPermadeath: () => {
            // Called on page load if user is already dead
            console.log("Game: Permadeath lock active");
            ui.startScreen.classList.remove('active');
            ui.startScreen.classList.add('hidden');

            ui.gameOverScreen.classList.remove('hidden');
            ui.gameOverScreen.classList.add('active');
        },
        onVictory: () => {
            log("MISSION SUCCESS: TARGET REACHED");
            // Minimal victory screen using Start Screen DOM with changed text
            ui.hud.classList.add('hidden');
            ui.startScreen.classList.remove('hidden');
            ui.startScreen.classList.add('active');

            ui.startScreen.querySelector('.title').innerText = "MISSION COMPLETE";
            ui.startScreen.querySelector('.subtitle').innerText = "System Integrity Preserved.";
            ui.startBtn.innerText = "START NEW SIMULATION";
        }
    });

    // 3. Skill System Logic
    const skillNodes = document.querySelectorAll('.skill-node');
    let selectedSkill = null;

    function getSkillDescription(skill) {
        const descriptions = {
            'survival': "Basic survival instincts. [UNLOCKED]",
            'chemistry_1': "Alchemy I: Ability to identify volatile compounds.",
            'engineering_1': "Tinkerer I: Basic mechanical understanding."
        };
        return descriptions[skill] || "Unknown Neural Pathway";
    }

    function checkUnlockStatus(skill) {
        const unlocked = systems.state.player.skills[skill];

        if (unlocked) {
            ui.unlockBtn.innerText = "UNLOCKED";
            ui.unlockBtn.disabled = true;
            ui.unlockBtn.style.color = "var(--color-copper)";
            ui.unlockBtn.style.borderColor = "var(--color-copper)";
        } else {
            // Check Prereqs (Simple implementation: unlocked by default for demo if locked)
            const canUnlock = true;

            if (canUnlock) {
                ui.unlockBtn.innerText = "UNLOCK (COST: Free)";
                ui.unlockBtn.disabled = false;
                ui.unlockBtn.style.color = "var(--color-accent)";
                ui.unlockBtn.style.borderColor = "var(--color-accent)";
            } else {
                ui.unlockBtn.innerText = "LOCKED";
                ui.unlockBtn.disabled = true;
            }
        }
    }

    function updateSkillUI() {
        skillNodes.forEach(node => {
            const skill = node.dataset.skill;
            if (systems.state.player.skills[skill]) {
                node.classList.add('unlocked');
            } else {
                node.classList.remove('unlocked');
            }
        });
    }

    // 4. Game Loop
    let lastTime = 0;
    function gameLoop(timestamp) {
        if (!lastTime) lastTime = timestamp;
        const deltaTime = (timestamp - lastTime) / 1000; // in seconds
        lastTime = timestamp;

        // Update Physics/Logic (Only if not in menus)
        const inMenu = ui.skillTree.classList.contains('active') ||
            ui.startScreen.classList.contains('active') ||
            ui.gameOverScreen.classList.contains('active');

        if (!inMenu) {
            systems.update(deltaTime);
        }

        // Render Frame
        renderer.render(systems.state);

        // Update HUD (if active game)
        if (systems.state.active) {
            updateHUD();
        }

        requestAnimationFrame(gameLoop);
    }

    function updateHUD() {
        const hp = systems.state.player.stats.hp;
        const max = systems.state.player.stats.maxHp;
        ui.healthBar.style.width = `${(hp / max) * 100}%`;
    }

    // 5. Input Handlers / Game Flow

    // Toggle Skill Tree
    window.addEventListener('keydown', (e) => {
        if (e.code === 'KeyE' && systems.state.active && !systems.state.player.dead) {
            ui.skillTree.classList.toggle('hidden');
            ui.skillTree.classList.toggle('active');
            updateSkillUI();
        }
    });

    ui.closeSkillsBtn.addEventListener('click', () => {
        ui.skillTree.classList.add('hidden');
        ui.skillTree.classList.remove('active');
    });

    // Skill Node Interaction
    skillNodes.forEach(node => {
        node.addEventListener('click', () => {
            // Visual Selection
            skillNodes.forEach(n => n.classList.remove('active'));
            node.classList.add('active');

            selectedSkill = node.dataset.skill;
            const skillName = node.querySelector('.label').innerText;

            // Update Info Panel
            ui.skillTitle.innerText = skillName;
            ui.skillDesc.innerText = getSkillDescription(selectedSkill);

            // Check Unlock State
            checkUnlockStatus(selectedSkill);
        });
    });

    ui.unlockBtn.addEventListener('click', () => {
        if (!selectedSkill) return;

        // Unlock Logic
        systems.state.player.skills[selectedSkill] = true;

        // Update UI
        checkUnlockStatus(selectedSkill);
        updateSkillUI();
        log(`NEURAL PATHWAY ESTABLISHED: ${selectedSkill}`);
    });

    // Main Buttons
    ui.startBtn.addEventListener('click', () => {
        // Check if we are in Victory state (button text change)
        if (ui.startBtn.innerText.includes("NEW SIMULATION")) {
            systems.resetPlayer(); // Full reset vs Reboot
            ui.startBtn.innerText = "INITIALIZE RUN";
        }

        ui.startScreen.classList.add('hidden');
        ui.startScreen.classList.remove('active');

        ui.hud.classList.remove('hidden');

        systems.startGame();
        log("SIMULATION STARTED");
    });

    ui.restartBtn.addEventListener('click', () => {
        systems.reboot(); // Clear local storage logic

        ui.gameOverScreen.classList.add('hidden');
        ui.gameOverScreen.classList.remove('active');

        ui.hud.classList.remove('hidden');

        // Slight delay to ensure state is clean?
        systems.startGame();
        log("REBOOT SEQUENCE COMPLETE. MEMORY WIPED.");
    });

    // Start Loop
    requestAnimationFrame(gameLoop);

    console.log("Project Dragon Initialized via Spec-Kit");
});
