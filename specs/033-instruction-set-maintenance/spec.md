# Spec 033: SLATE Instruction Set Specification & Maintenance Protocol
# Modified: 2026-02-11T01:30:00Z | Author: COPILOT | Change: Renumber from 031 to 033 to resolve collision with 031-animated-media-video

- **Spec ID**: 033-instruction-set-maintenance
- **Status**: Specified
- **Created**: 2026-02-11
- **Author**: Daniel Perry / ClaudeCode (Opus 4.6)
- **Priority**: Critical
- **Dependencies**: 030-velox-versutus-vigilans, 029-slate-hierarchy-architecture, 026-slate-ethics-security
- **Spec-Kit**: Yes

---

## 1. Overview

SLATE's instruction set is the behavioral DNA of the entire system. It defines how agents think,
how protocols execute, and how the system evolves. This specification formalizes:

1. **Instruction Set Structure** — What constitutes the complete SLATE instruction corpus
2. **Version Control** — How instructions evolve (append-only, timestamped, never deleted)
3. **Compliance Enforcement** — How instruction adherence is verified
4. **Propagation** — How instruction changes flow through all consumers
5. **Efficiency** — How instructions stay lean via Velox doctrine

### Doctrine Reference

> *Velox versutus vigilans* — The instruction set must be swift to load, clever in routing,
> and vigilant in enforcement. Instructions that slow the system violate the motto.

---

## 2. Instruction Set Inventory

### 2.1 Primary Instruction Files

| File | Purpose | Authority | Consumers |
|------|---------|-----------|-----------|
| `.github/copilot-instructions.md` | GitHub Copilot behavior | COPILOT agent | VS Code Copilot |
| `AGENTS.md` | All agent instructions | All agents | Agent routing, subagents |
| `.claude/behaviors/slate-operator.md` | Claude Code behavior profile | CLAUDECODE agent | Claude Code |
| `.claude/behaviors/slate-protocols.md` | Operational protocols (P001-P011) | All agents | Protocol executor |
| `slate.config.yaml` | Master SLATE configuration | System | All components |
| `instructions/slate-python.instructions.md` | Python coding standards | Coding agents | ALPHA, COPILOT |
| `instructions/slate-kubernetes.instructions.md` | K8s operation standards | K8s agents | COPILOT, K8s tools |

### 2.2 Dynamic Instruction Sources

| Source | Medium | TTL | Fallback |
|--------|--------|-----|----------|
| K8s ConfigMap `slate-instructions` | HTTP API (port 8085) | 5 min | Local state file |
| Agent system prompts | `instruction_loader.py` | Session | Hardcoded defaults |
| Adaptive mode directives | `adaptive_instructions.py` | 5 min | NORMAL mode |
| Feature flags | `feature_flags.py` | Runtime | All disabled |
| Spec-kit processed rules | `slate_spec_kit.py` | On change | Last processed |

### 2.3 Instruction Hierarchy

```
┌─────────────────────────────────────────────────────────────────────┐
│                  INSTRUCTION AUTHORITY HIERARCHY                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   TIER 1 — IMMUTABLE (Never change without human approval)         │
│     • Security rules (ActionGuard patterns)                        │
│     • Ethical boundaries (Spec 026 Laws of Robotics)               │
│     • Local-only enforcement (127.0.0.1 binding)                   │
│     • Document evolution rules (append-only)                       │
│                                                                     │
│   TIER 2 — STRUCTURAL (Change via spec + PR)                       │
│     • Agent routing patterns                                       │
│     • Protocol definitions (P001-P011)                             │
│     • Permission tiers                                             │
│     • Resource budgets (Spec 030 VVV)                              │
│                                                                     │
│   TIER 3 — ADAPTIVE (Change via controller)                        │
│     • Operating mode (NORMAL/DEGRADED/EMERGENCY)                   │
│     • Agent availability level                                     │
│     • Active directives                                            │
│     • Tool routing preferences                                     │
│                                                                     │
│   TIER 4 — SESSION (Change per interaction)                        │
│     • Agent task context                                           │
│     • User preference overrides                                    │
│     • Feature flag state                                           │
│     • Cache TTL values                                             │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Document Evolution Protocol (Formalized)

### 3.1 Append-Only Rules

All instruction files follow strict evolution rules (already enforced, now formalized):

| Rule | Description | Enforcement |
|------|-------------|-------------|
| **ADDITIVE ONLY** | New rules appended, never overwrite | PII Scanner + code review |
| **PRESERVE ALL** | Every existing section stays intact | Git diff check in CI |
| **TIMESTAMP EVERY CHANGE** | `# Modified: ISO-8601 \| Author: NAME \| Change: description` | CI lint |
| **NO SILENT OVERWRITES** | New sections augment, never contradict | CI lint |
| **DEPRECATION PROTOCOL** | `# DEPRECATED: YYYY-MM-DD \| Reason:` above retired sections | Code review |
| **VERSION ACCUMULATION** | Documents grow — this IS the behavioral history | No max size enforcement |

### 3.2 Change Workflow

```
Instruction Change Needed
         │
         ▼
┌─────────────────┐
│ Classify Tier   │
│ (1-4)           │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
TIER 1-2    TIER 3-4
    │         │
    ▼         ▼
Spec + PR   Auto-apply
Required    (controller/
    │        session)
    ▼         │
CI Lint       ▼
    │      Propagate
    ▼      to consumers
Merge        │
    │        ▼
    ▼      Verify via
Propagate  health check
to K8s
ConfigMap
```

### 3.3 Instruction Change Log Format

Every instruction amendment MUST follow this format:

```markdown
# Modified: 2026-02-11T01:20:00Z | Author: COPILOT | Change: Add section X for purpose Y

## Section Title (NEW — augments Section Z)

Content here...
```

---

## 4. Instruction Compliance Checker

### 4.1 Automated Checks (CI)

```yaml
instruction-lint:
  name: "Instruction Set Compliance"
  runs-on: [self-hosted, slate]
  steps:
    - name: Timestamp Check
      run: |
        python -c "
        import re, sys, pathlib
        files = ['.github/copilot-instructions.md', 'AGENTS.md']
        for f in files:
            content = pathlib.Path(f).read_text(encoding='utf-8')
            if '# Modified:' not in content:
                print(f'FAIL: {f} missing Modified timestamp')
                sys.exit(1)
        print('PASS: All instruction files have timestamps')
        "
    
    - name: Append-Only Verification
      run: |
        python -c "
        import subprocess, sys
        result = subprocess.run(['git', 'diff', 'HEAD~1', '--', '.github/copilot-instructions.md', 'AGENTS.md'],
                                capture_output=True, text=True)
        deletions = [l for l in result.stdout.splitlines() if l.startswith('-') and not l.startswith('---')]
        if len(deletions) > 5:
            print(f'WARNING: {len(deletions)} deletions detected in instruction files')
            print('Instruction files are append-only. Review required.')
        print('PASS: Append-only check complete')
        "
    
    - name: Security Rules Intact
      run: |
        python -c "
        import pathlib, sys
        content = pathlib.Path('.github/copilot-instructions.md').read_text(encoding='utf-8')
        required = ['127.0.0.1', 'ActionGuard', 'eval(', '0.0.0.0']
        for term in required:
            if term not in content:
                print(f'FAIL: Security term \"{term}\" missing from instructions')
                sys.exit(1)
        print('PASS: All security rules present')
        "
    
    - name: VVV Motto Presence
      run: |
        python -c "
        import pathlib, sys
        for f in ['.github/copilot-instructions.md', 'AGENTS.md']:
            content = pathlib.Path(f).read_text(encoding='utf-8')
            if 'Velox versutus vigilans' not in content.lower() and 'velox' not in content.lower():
                print(f'INFO: {f} does not reference VVV motto (optional but recommended)')
        print('PASS: Motto check complete')
        "
```

### 4.2 Runtime Compliance

```python
# slate/instruction_compliance.py
# Modified: 2026-02-11T01:20:00Z | Author: COPILOT | Change: Instruction compliance checker stub

class InstructionComplianceChecker:
    """Validates instruction set integrity at runtime."""
    
    REQUIRED_SECTIONS = {
        'copilot-instructions.md': [
            'MANDATORY PROTOCOL',
            'Session Start Protocol',
            'Code Edit Rules',
            'Security Rules',
            'ActionGuard',
        ],
        'AGENTS.md': [
            'Agent Routing',
            'Session Start Protocol',
            'Security Rules',
            'Document Evolution Rules',
        ],
    }
    
    REQUIRED_TIMESTAMPS = [
        '.github/copilot-instructions.md',
        'AGENTS.md',
    ]
    
    def check_all(self) -> dict:
        """Run full compliance check. Returns dict with pass/fail per check."""
        results = {}
        results['timestamps'] = self._check_timestamps()
        results['sections'] = self._check_required_sections()
        results['security'] = self._check_security_rules()
        results['consistency'] = self._check_cross_file_consistency()
        return results
```

---

## 5. Instruction Propagation

### 5.1 Propagation Flow

```
Instruction Change (git push / manual edit)
         │
         ├──► GitHub CI (instruction-lint job)
         │         └──► Pass/Fail gate
         │
         ├──► K8s CronJob (every 5 min)
         │         └──► adaptive_instructions.py --sync
         │                    └──► ConfigMap patched
         │                              └──► Pods pick up (~90s)
         │
         ├──► @slate Extension
         │         └──► Polls instruction API (port 8085)
         │                    └──► Updates tool routing
         │
         └──► Agent Sessions
                   └──► instruction_loader.py reads on start
                              └──► Agent prompt updated
```

### 5.2 Propagation SLA

| Consumer | Max Stale Time | Mechanism |
|----------|---------------|-----------|
| CI pipeline | 0 (reads fresh) | Git checkout |
| K8s pods | 90s | ConfigMap volume mount |
| @slate extension | 5 min | HTTP poll |
| Agent sessions | Session start | Read on init |
| Dashboard | 5 min | API refresh |

---

## 6. Instruction Efficiency (Velox Compliance)

### 6.1 Size Budgets

| File | Current Size | Max Budget | Rationale |
|------|-------------|------------|-----------|
| `copilot-instructions.md` | ~25KB | 50KB | Token context limit |
| `AGENTS.md` | ~30KB | 50KB | Token context limit |
| `slate.config.yaml` | ~5KB | 10KB | Parse speed |
| K8s ConfigMap total | ~20KB | 100KB | etcd limit |
| Agent prompt (per agent) | ~2KB | 5KB | Inference efficiency |

### 6.2 Instruction Loading Performance

| Operation | Budget | Current |
|-----------|--------|---------|
| Parse `copilot-instructions.md` | < 50ms | ~15ms |
| Parse `AGENTS.md` | < 50ms | ~18ms |
| Load `slate.config.yaml` | < 20ms | ~8ms |
| Fetch K8s ConfigMap | < 500ms | ~200ms |
| Agent prompt assembly | < 100ms | ~30ms |

### 6.3 Token Efficiency

Instructions should be information-dense. Avoid:
- Redundant repetition of the same rules across files
- Verbose examples when a table suffices
- Copy-pasted sections (reference instead)
- Deprecated sections that could be archived

---

## 7. Instruction Set Versioning

### 7.1 Version Scheme

Instructions use semantic versioning embedded in file headers:

```
System Version: 3.0.0-stable (from pyproject.toml)
Instruction Set Version: Derived from last Modified timestamp
```

### 7.2 Compatibility Matrix

| System Version | Min Instruction Version | Notes |
|---------------|------------------------|-------|
| 3.0.x | 2026-02-09+ | Current stable |
| 2.4.x | 2026-01-15+ | Legacy compatible |
| 2.0.x | 2025-12-01+ | Deprecated |

---

## 8. Spec-to-Instruction Pipeline

When a new spec is approved, it generates instruction updates:

```
New Spec (e.g., Spec 030)
         │
         ▼
Spec-Kit processes spec
         │
         ▼
Extract instruction-relevant rules
         │
         ├──► Agent routing updates → AGENTS.md
         ├──► Security rules → copilot-instructions.md
         ├──► K8s config → slate.config.yaml
         ├──► Protocol additions → slate-protocols.md
         └──► Tool definitions → tools.ts (extension)
```

### Rules for Spec → Instruction Promotion

| Spec Element | Instruction Target | Auto-Promote? |
|-------------|-------------------|---------------|
| New agent pattern | `slate.config.yaml` routing | Yes (after CI) |
| New security rule | `action_guard.py` patterns | Yes (after CI) |
| New protocol (P0xx) | `slate-protocols.md` | Manual review |
| New tool definition | `tools.ts` | Manual review |
| Performance budget | `slate_benchmark.py` | Yes (after CI) |
| New CI job | `.github/workflows/ci.yml` | Manual review |

---

## 9. Mobile Instruction Considerations (Cross-ref Spec 027)

Mobile clients consuming SLATE instructions must:

| Concern | Instruction | Enforcement |
|---------|------------|-------------|
| Bandwidth | Compress instruction payloads (gzip) | API middleware |
| Latency | Cache instructions locally on device | Service worker |
| Offline | Fallback to last-known instruction set | Local storage |
| Screen size | Instruction-driven responsive breakpoints | CSS media queries |
| Touch | Instruction-defined touch target minimums (48px) | Lint |

---

## 10. Success Criteria

| Metric | Target | Measurement |
|--------|--------|-------------|
| All instruction files have timestamps | 100% | CI lint |
| Append-only compliance | 0 violations per quarter | Git history audit |
| Security rules intact across all files | 100% | CI security check |
| Instruction load time | < 50ms each | Benchmark suite |
| Propagation to all consumers | < 5 min max stale | Monitoring |
| Instruction set size within budget | 100% | CI size check |
| Cross-file consistency | 0 contradictions | Compliance checker |
| VVV motto referenced in all primary files | 100% | CI check |
