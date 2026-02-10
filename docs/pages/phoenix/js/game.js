<!-- docs/pages/dragon/index.html -->
<!DOCTYPE html>
<html lang="en">

<head>
    <!-- ... (previous head) -->
</head>

<body class="dragon-theme">
    <div class="slate-overlay"></div>

    <!-- ... (navigation/header) -->

    <main class="game-container">
        <!-- ... (canvas layer) -->

        <div id="uiLayer">
            <!-- ... (start screen and hud) -->

            <!-- Expanded Skill Tree UI -->
            <div id="skillTree" class="screen hidden">
                <h2 class="title">EVOLUTION MATRIX</h2>
                <div class="tree-container">
                    <!-- Central Node -->
                    <div class="skill-node unlocked" data-skill="survival">
                        <div class="icon">★</div>
                        <div class="label">SURVIVALIST (0 XP)</div>
                    </div>

                    <!-- Combat Branch -->
                    <div class="skill-connector"></div>
                    <div class="skill-node unlocked" data-skill="combat_1">
                        <div class="icon">⚔️</div>
                        <div class="label">COMBATANT (50 XP)</div>
                    </div>
                    <div class="skill-connector"></div>
                    <div class="skill-node locked" data-skill="power_strike">
                        <div class="icon">🔥</div>
                        <div class="label">POWER STRIKE (100 XP)</div>
                    </div>
                    <!-- ... add more combat skills here -->

                    <!-- Magic Branch -->
                    <div class="skill-connector"></div>
                    <div class="skill-node unlocked" data-skill="magic_1">
                        <div class="icon">✨</div>
                        <div class="label">MAGE (50 XP)</div>
                    </div>
                    <!-- ... add more magic skills here -->

                    <!-- Exploration Branch -->
                    <div class="skill-connector"></div>
                    <div class="skill-node unlocked" data-skill="exploration_1">
                        <div class="icon">🔍</div>
                        <div class="label">EXPLORER (50 XP)</div>
                    </div>
                    <!-- ... add more exploration skills here -->

                    <!-- Info Panel -->
                    <div class="skill-info"></div>
                </div>
            </div>

            <!-- ... (other screens) -->
        </div>
    </main>
</body>

</html>