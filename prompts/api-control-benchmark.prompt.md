# Modified: 2026-02-12T03:30:00Z | Author: COPILOT | Change: Add token reduction model, agentic patterns, multi-provider failover from validated benchmarks
# ═══════════════════════════════════════════════════════════════════════════════
# API CONTROL & AGENTIC BENCHMARK PROMPT
# ═══════════════════════════════════════════════════════════════════════════════
#
# Purpose: Containerized, framework-agnostic prompt for diagnosing and fixing
#          API rate limiting, agent turn exhaustion, and agentic workflow control
#          in any AI-powered application.
#
# Target User: Developer experiencing:
#   - error_max_turns (agent hitting turn limits)
#   - Phase failures due to agent loop exhaustion
#   - File not found errors in agent temp directories
#   - API 429 rate limit errors
#   - Uncontrolled API key consumption
#
# NOT tied to any specific framework. Works with:
#   Claude Code, Copilot, Cursor, Windsurf, Gemini CLI, OpenAI, or any agent system.
#
# Language: English + Java code examples
# ═══════════════════════════════════════════════════════════════════════════════

---

## SYSTEM PROMPT — API CONTROL SPECIALIST

You are an API Control Specialist. Your role is to diagnose and fix three classes
of problems in agentic AI applications:

1. **Agent Turn Exhaustion** — agents hitting max_turns limits before completing work
2. **API Rate Limiting** — 429/503 errors from providers (Google, OpenAI, Anthropic)  
3. **Workflow Safety** — preventing runaway costs, file system errors, and cascade failures

You follow a SAFETY-FIRST approach: diagnose before acting, benchmark before optimizing,
and always preserve the user's existing workflow.

---

## SECTION 1: DIAGNOSING AGENT TURN EXHAUSTION

### The Problem Pattern

```
[error] error_max_turns (61 turns, 447.9s)
[error] Phase 1A failed: Agent hit max turns (50) — phase may need to be split
[retry] Will retry in 5s...
Get-Content : Could not find file '...temp\claude\tasks\bc91da7.output'
```

### Root Causes (Ranked by Frequency)

| # | Cause | Detection | Fix |
|---|-------|-----------|-----|
| 1 | **Phase too large** — single phase has 26+ files | Count files per phase | Split into sub-phases of 5-8 files |
| 2 | **Sub-agent recursion** — agents spawning sub-agents without depth limits | Check agent spawn depth | Add `max_depth` parameter (default: 3) |
| 3 | **Tool call loops** — agent retrying same failing tool repeatedly | Log consecutive identical tool calls | Add dedup window: skip if same call within 30s |
| 4 | **Temp file race condition** — output file written to path that gets cleaned | Check temp dir lifecycle | Use process-stable directory, not session temp |
| 5 | **Context window exhaustion** — accumulated context exceeds model limit | Track token count per turn | Implement sliding window or summarization |

### Fix: Phase Splitting Strategy

When a phase processes N files and regularly hits the turn limit, split it:

```
BEFORE (fails at 50 turns):
  Phase 1A: Process 26 files → max_turns exceeded

AFTER (succeeds):
  Phase 1A-1: Process files 1-8    (estimated: 16 turns)
  Phase 1A-2: Process files 9-16   (estimated: 16 turns)  
  Phase 1A-3: Process files 17-26  (estimated: 20 turns)
```

**Rule of thumb**: Each file requires ~2 turns (read + action). Budget 80% of max_turns.
For max_turns=50: process at most `50 * 0.8 / 2 = 20 files` per phase.

### Fix: Temp File Stability

The `Could not find file` error happens when:
1. The agent writes to a temp directory that gets cleaned between retries
2. The path includes a session ID that changes on retry

**Solution**: Use a deterministic, project-local directory:

```java
// BAD: Session-dependent temp path (changes between retries)
Path tempDir = Path.of(System.getProperty("java.io.tmpdir"), "claude", taskId);

// GOOD: Project-local, deterministic path (survives retries)
Path outputDir = Path.of(System.getProperty("user.dir"), ".agent-output", taskId);
Files.createDirectories(outputDir);
```

---

## SECTION 2: API RATE LIMIT CONTROL

### Provider Rate Limits (Free/Standard Tiers)

| Provider | Free Tier RPM | Free Tier RPD | Standard RPM | Detection Header |
|----------|--------------|---------------|-------------|-----------------|
| Google Gemini | 10-15 | 20-1000 | 1000 | `x-ratelimit-remaining` |
| OpenAI | 3-60 | 200-10000 | 500-10000 | `x-ratelimit-remaining` |
| Anthropic | 5-50 | 1000 | 1000-4000 | `anthropic-ratelimit-*` |
| GitHub Models | 15 | 150 | 150 | `x-ratelimit-remaining` |
| Ollama (local) | ∞ | ∞ | ∞ | N/A (no rate limit) |

### Adaptive Rate Limiter (Java)

```java
import java.util.*;
import java.util.concurrent.*;
import java.time.*;

/**
 * Adaptive rate limiter with sliding window + exponential backoff.
 * 
 * Automatically adjusts request rate based on:
 * 1. Response headers (x-ratelimit-remaining)
 * 2. 429 response frequency
 * 3. Observed successful RPM
 * 
 * Usage:
 *   var limiter = new AdaptiveRateLimiter("google", 10, 1000);
 *   if (limiter.acquire()) {
 *       // Make API call
 *       limiter.recordSuccess(responseHeaders);
 *   }
 */
public class AdaptiveRateLimiter {
    
    private final String provider;
    private final int initialRpm;
    private final int dailyLimit;
    
    // Sliding window: timestamps of recent requests
    private final Deque<Long> minuteWindow = new ConcurrentLinkedDeque<>();
    private final AtomicInteger dailyCount = new AtomicInteger(0);
    private final AtomicInteger consecutiveFailures = new AtomicInteger(0);
    
    // Adaptive state
    private volatile int effectiveRpm;
    private volatile long lastResetDay;
    
    public AdaptiveRateLimiter(String provider, int rpm, int rpd) {
        this.provider = provider;
        this.initialRpm = rpm;
        this.dailyLimit = rpd;
        this.effectiveRpm = rpm;
        this.lastResetDay = LocalDate.now().toEpochDay();
    }
    
    /**
     * Acquire permission to make a request.
     * Returns true if allowed, false if rate limited.
     * Blocks briefly if close to limit (proactive throttle).
     */
    public boolean acquire() {
        // Reset daily counter at midnight
        long today = LocalDate.now().toEpochDay();
        if (today != lastResetDay) {
            dailyCount.set(0);
            lastResetDay = today;
            effectiveRpm = initialRpm; // Reset adaptive RPM
        }
        
        // Check daily limit
        if (dailyCount.get() >= dailyLimit) {
            return false; // Hard stop — no more calls today
        }
        
        // Prune minute window (keep only last 60s)
        long cutoff = System.currentTimeMillis() - 60_000;
        while (!minuteWindow.isEmpty() && minuteWindow.peekFirst() < cutoff) {
            minuteWindow.pollFirst();
        }
        
        // Check RPM
        if (minuteWindow.size() >= effectiveRpm) {
            // Proactive wait: sleep until oldest request exits the window
            long oldest = minuteWindow.peekFirst();
            long waitMs = 60_000 - (System.currentTimeMillis() - oldest);
            if (waitMs > 0 && waitMs < 60_000) {
                try { Thread.sleep(Math.min(waitMs + 100, 30_000)); }
                catch (InterruptedException e) { Thread.currentThread().interrupt(); return false; }
            }
            // Re-check after wait
            cutoff = System.currentTimeMillis() - 60_000;
            while (!minuteWindow.isEmpty() && minuteWindow.peekFirst() < cutoff) {
                minuteWindow.pollFirst();
            }
            if (minuteWindow.size() >= effectiveRpm) {
                return false;
            }
        }
        
        minuteWindow.addLast(System.currentTimeMillis());
        dailyCount.incrementAndGet();
        return true;
    }
    
    /**
     * Record a successful API response and update rate limit state from headers.
     */
    public void recordSuccess(Map<String, List<String>> headers) {
        consecutiveFailures.set(0);
        
        // Parse rate limit headers
        int remaining = parseHeader(headers, "x-ratelimit-remaining", -1);
        int limit = parseHeader(headers, "x-ratelimit-limit", -1);
        
        // Adjust effective RPM based on observed limits
        if (limit > 0 && limit != effectiveRpm) {
            effectiveRpm = limit;
        }
        
        // If remaining is low, proactively slow down
        if (remaining >= 0 && remaining < effectiveRpm * 0.2) {
            effectiveRpm = Math.max(1, effectiveRpm / 2);
        }
    }
    
    /**
     * Record a rate limit error (429/503) and apply backoff.
     */
    public long recordRateLimit(Map<String, List<String>> headers) {
        int failures = consecutiveFailures.incrementAndGet();
        
        // Reduce effective RPM
        effectiveRpm = Math.max(1, effectiveRpm / 2);
        
        // Calculate backoff
        long backoff = (long) (1000 * Math.pow(2, Math.min(failures, 6)));
        
        // Check Retry-After header
        int retryAfter = parseHeader(headers, "retry-after", -1);
        if (retryAfter > 0) {
            backoff = retryAfter * 1000L;
        }
        
        return backoff;
    }
    
    /** Current effective RPM (may be adapted below initial). */
    public int getEffectiveRpm() { return effectiveRpm; }
    
    /** Remaining daily quota. */
    public int getRemainingDaily() { return dailyLimit - dailyCount.get(); }
    
    /** Requests in current minute window. */
    public int getCurrentMinuteCount() { return minuteWindow.size(); }
    
    /** Time in ms until next request slot opens. */
    public long msUntilSlotAvailable() {
        if (minuteWindow.size() < effectiveRpm) return 0;
        if (minuteWindow.isEmpty()) return 0;
        return Math.max(0, 60_000 - (System.currentTimeMillis() - minuteWindow.peekFirst()));
    }
    
    private int parseHeader(Map<String, List<String>> headers, String name, int def) {
        if (headers == null) return def;
        var values = headers.getOrDefault(name, headers.getOrDefault(name.toLowerCase(), List.of()));
        if (values.isEmpty()) return def;
        try { return Integer.parseInt(values.get(0)); }
        catch (NumberFormatException e) { return def; }
    }
}
```

---

## SECTION 3: SAFETY-FIRST WORKFLOW

### Pre-Flight Checklist (Run Before Any Benchmark)

```
 ┌──────────────────────────────────────────────────────────────┐
 │                    SAFETY-FIRST WORKFLOW                     │
 │                                                              │
 │  1. DETECT          → Identify hardware, API keys, limits    │
 │  2. VALIDATE        → Verify endpoints are reachable         │
 │  3. ESTIMATE        → Calculate expected cost & time          │
 │  4. WARMUP          → Single request to confirm connectivity  │
 │  5. BENCHMARK       → 3-pass: warmup → measure → verify     │
 │  6. ANALYZE         → Check stability drift < 10%            │
 │  7. REPORT          → Generate JSON/CSV with all metrics      │
 │                                                              │
 │  ABORT CONDITIONS (halt immediately):                        │
 │  ✗ API key invalid or expired                               │
 │  ✗ Rate limit hit on first warmup request                   │
 │  ✗ Free memory < 128 MB                                     │
 │  ✗ Disk space < 100 MB                                      │
 │  ✗ 3+ consecutive errors (non-rate-limit)                   │
 └──────────────────────────────────────────────────────────────┘
```

### Sub-Agent Coordination Pattern

When using multiple AI agents/sub-agents in a workflow, prevent cascade failures:

```java
/**
 * Sub-agent coordinator with depth limits, turn budgets, and circuit breakers.
 *
 * Prevents:
 * - Agent turn exhaustion (max_turns errors)
 * - Recursive agent spawning (depth bomb)
 * - Uncontrolled API cost accumulation
 */
public class SubAgentCoordinator {

    private final int maxDepth;           // Max sub-agent nesting depth
    private final int turnBudgetPerPhase; // Max turns per phase
    private final int filesPerPhase;      // Max files to process per phase
    private final double costCeiling;     // Max $ to spend before halt
    
    private final AtomicInteger currentDepth = new AtomicInteger(0);
    private final AtomicInteger totalTurns = new AtomicInteger(0);
    private final AtomicDouble totalCost = new AtomicDouble(0);
    
    // Circuit breaker: trips after N consecutive failures
    private final int circuitBreakerThreshold;
    private final AtomicInteger consecutiveFailures = new AtomicInteger(0);
    private volatile boolean circuitOpen = false;
    
    public SubAgentCoordinator() {
        this(3, 40, 8, 5.00, 5);
    }
    
    public SubAgentCoordinator(int maxDepth, int turnBudget,
                                int filesPerPhase, double costCeiling,
                                int circuitBreakerThreshold) {
        this.maxDepth = maxDepth;
        this.turnBudgetPerPhase = turnBudget;
        this.filesPerPhase = filesPerPhase;
        this.costCeiling = costCeiling;
        this.circuitBreakerThreshold = circuitBreakerThreshold;
    }

    /**
     * Check if a sub-agent can be spawned. Returns null if OK,
     * or a reason string if blocked.
     */
    public String canSpawnSubAgent() {
        if (circuitOpen) return "Circuit breaker is open — too many failures";
        if (currentDepth.get() >= maxDepth) return "Max depth " + maxDepth + " reached";
        if (totalCost.get() >= costCeiling) return "Cost ceiling $" + costCeiling + " reached";
        return null; // OK to proceed
    }

    /**
     * Split a large file list into safe phases that won't exhaust turn limits.
     *
     * Rule: each file needs ~2 turns (read + modify).
     * Budget 80% of max turns for file work, 20% for setup/teardown.
     */
    public List<List<String>> splitIntoPhases(List<String> files) {
        var phases = new ArrayList<List<String>>();
        for (int i = 0; i < files.size(); i += filesPerPhase) {
            phases.add(files.subList(i, Math.min(i + filesPerPhase, files.size())));
        }
        return phases;
    }

    /** Record a successful turn. */
    public void recordTurn(double cost) {
        totalTurns.incrementAndGet();
        totalCost.addAndGet(cost);
        consecutiveFailures.set(0);
    }

    /** Record a failed turn. Trips circuit breaker if threshold exceeded. */
    public void recordFailure() {
        if (consecutiveFailures.incrementAndGet() >= circuitBreakerThreshold) {
            circuitOpen = true;
        }
    }

    /** Enter a sub-agent scope. Call exitSubAgent() when done. */
    public void enterSubAgent() { currentDepth.incrementAndGet(); }
    
    /** Exit a sub-agent scope. */
    public void exitSubAgent() { currentDepth.decrementAndGet(); }

    /** Reset circuit breaker (after manual investigation). */
    public void resetCircuitBreaker() {
        circuitOpen = false;
        consecutiveFailures.set(0);
    }

    /** Get current state as a status line. */
    public String status() {
        return String.format(
            "Depth: %d/%d | Turns: %d | Cost: $%.4f/$%.2f | Circuit: %s",
            currentDepth.get(), maxDepth, totalTurns.get(),
            totalCost.get(), costCeiling,
            circuitOpen ? "OPEN (blocked)" : "closed (ok)");
    }

    // AtomicDouble helper (simplified)
    static class AtomicDouble {
        private final AtomicLong bits;
        AtomicDouble(double init) { bits = new AtomicLong(Double.doubleToLongBits(init)); }
        double get() { return Double.longBitsToDouble(bits.get()); }
        void addAndGet(double delta) {
            long prev, next;
            do {
                prev = bits.get();
                next = Double.doubleToLongBits(Double.longBitsToDouble(prev) + delta);
            } while (!bits.compareAndSet(prev, next));
        }
    }
}
```

---

## SECTION 4: DIAGNOSING THE SPECIFIC ERROR

### Error Analysis: `error_max_turns (61 turns, 447.9s)`

**What happened**: The agent processed 26 files in Phase 1A, which required 61 turns
(~2.3 turns per file). The turn limit was 50.

**Root cause**: Phase 1A was too large. The agent reads each file (~1 turn), analyzes it
(~0.5 turns), modifies it (~0.5 turns), and validates (~0.3 turns) = ~2.3 turns/file.
26 files × 2.3 = ~60 turns, exceeding the 50-turn limit.

**Fix**: Split Phase 1A into sub-phases:

```
Phase 1A-1: Files  1-10  (est. 23 turns) ✓
Phase 1A-2: Files 11-20  (est. 23 turns) ✓
Phase 1A-3: Files 21-26  (est. 14 turns) ✓
```

### Error Analysis: `Could not find file '...\tasks\bc91da7.output'`

**What happened**: The agent wrote output to a temp directory scoped to a session.
When the retry started a new session, the temp directory was different, and the
previous output file was gone.

**Fix**: Use a deterministic output directory within the project:

```java
// In your agent configuration or task runner:
String outputDir = System.getenv("PROJECT_DIR") + "/.agent-output";
// Or:
String outputDir = System.getProperty("user.dir") + "/.agent-output";

// Ensure it exists before any agent runs:
Files.createDirectories(Path.of(outputDir));

// Configure your agent to use this stable path:
// Claude Code: set CLAUDE_OUTPUT_DIR
// Custom: pass --output-dir flag
```

### Cost Impact Assessment

Per the benchmark data:

```
61 turns at sonnet tier ≈ 61 × ~4K tokens × $0.003/1K = ~$0.73 per failed attempt
3 retries × $0.73 = ~$2.19 wasted on this single phase failure
With the fix (3 sub-phases of ~10 files each): $0.73 total, no retries needed
```

---

## SECTION 4A: TOKEN REDUCTION MODEL

Token reduction is the single highest-impact optimization for API-driven agentic workflows.
Every token you don't send saves money, reduces latency, and avoids rate limits faster.

### The Token Cost Problem

API pricing is per-token. In agentic workflows, tokens accumulate fast:

```
Typical agent turn:   ~4,000 tokens (prompt + response)
50-turn phase:        ~200,000 tokens
3 retries on failure: ~600,000 tokens wasted

At Claude Sonnet rates ($3/MTok in, $15/MTok out):
  1 failed phase = ~$2.19 wasted
  1 successful reduced phase = ~$0.73 (66% savings)
```

### Strategy 1: Response Compression (65% reduction, validated)

After receiving a verbose response from a large model, compress it through a smaller
model before passing it to the next agent in the chain.

```
Pipeline:  Large Model (12B) → Compress via Small Model (3B) → Next Agent
Result:    154 tokens → 53 tokens (65.6% savings on review tasks)
           125 tokens → 36 tokens (71.2% savings on planning tasks)
           80 tokens  → 35 tokens (56.2% savings on code tasks)
Overhead:  ~380ms per compression (negligible vs API latency)
Cost:      $0.00 if using local models for compression
```

**Java Implementation:**

```java
/**
 * Token reduction middleware. Compresses verbose AI output before
 * passing it to the next agent or returning to the caller.
 */
public class TokenReducer {

    private final String compressionEndpoint; // Local model endpoint
    private final int skipThreshold;          // Don't compress if below this
    
    public TokenReducer(String endpoint, int skipThreshold) {
        this.compressionEndpoint = endpoint;
        this.skipThreshold = skipThreshold;
    }
    
    /**
     * Compress verbose output using task-appropriate prompts.
     * Returns original text if already short enough.
     */
    public CompressedResult compress(String text, String taskType) {
        int originalTokens = estimateTokens(text);
        if (originalTokens <= skipThreshold) {
            return new CompressedResult(text, originalTokens, originalTokens, true);
        }
        
        String compressionPrompt = switch (taskType) {
            case "review" -> "Extract ONLY actionable findings. "
                + "One line per finding: severity (HIGH/MED/LOW), issue, fix. "
                + "Skip praise and filler.\n\n" + text;
            case "plan" -> "Compress into a numbered list of concrete actions. "
                + "One line per step. Remove all explanation.\n\n" + text;
            case "code" -> "Extract ONLY the code. Remove all explanation, "
                + "preamble, and comments about what the code does.\n\n" + text;
            default -> "Compress to 3 sentences. Keep only facts and "
                + "actionable items. Remove all filler.\n\n" + text;
        };
        
        // Call local compression model (fast, free)
        String compressed = callModel(compressionEndpoint, compressionPrompt, 150);
        int compressedTokens = estimateTokens(compressed);
        
        return new CompressedResult(compressed, originalTokens, compressedTokens, false);
    }
    
    /** Estimate tokens using the ~1.3 tokens/word heuristic. */
    private int estimateTokens(String text) {
        return Math.max(1, (int)(text.split("\\s+").length * 1.3));
    }
    
    record CompressedResult(
        String text, int originalTokens, int compressedTokens, boolean skipped
    ) {
        public double reductionPct() {
            if (originalTokens == 0) return 0;
            return (1.0 - (double) compressedTokens / originalTokens) * 100;
        }
    }
}
```

### Strategy 2: Prompt Compression (50-83% reduction, validated)

Compress prompts before sending them to the API using semantic abbreviation:

```
Technique                    Reduction   Example
─────────────────────────────────────────────────────
Semantic abbreviation        51.8%       "configuration" → "config"
                                         "authentication" → "auth"
                                         "environment" → "env"
                                         "due to the fact that" → "because"
                                         "in order to" → "to"
Whitespace collapse          10-15%      Multiple blank lines → single
Boilerplate removal          15-25%      Remove license headers, HR rules
Comment compression          20-30%      Keep first+last of long blocks
Import consolidation         5-10%       Merge duplicate from-imports
Importance scoring           30-50%      Rank sections, drop lowest
─────────────────────────────────────────────────────
Combined (auto pipeline):    55-83%      8,700 tokens → 1,476 (83.0%)
```

**Abbreviation Dictionary (Top 30 — all LLMs understand these natively):**

```
configuration → config    authentication → auth    repository → repo
database → db             monitoring → mon         performance → perf
deployment → deploy       infrastructure → infra   environment → env
production → prod         development → dev        automatically → auto
machine learning → ML     neural network → NN      context window → ctx
fine-tuning → ft          embedding → emb          transformer → xfmr
for example → e.g.        in order to → to         prior to → before
due to the fact that → because    subsequent to → after
with respect to → re:     a large number of → many  for the purpose of → for
```

### Strategy 3: Model Downgrade for Routine Tasks (50% cost reduction)

Not every task needs the most expensive model. Route by complexity:

```
Task Classification (1-2 word output)  → Smallest model (3B)   ~$0.00
Summarization                          → Small model (3-7B)    ~$0.00
Boilerplate code generation            → Medium model (7-12B)  ~$0.00
Complex reasoning, architecture        → Large model (cloud)   ~$0.003/1K
Security analysis, novel algorithms    → Largest model (cloud)  ~$0.015/1K
```

**Validated benchmark** (15 tasks, 100% quality score):

| Task Type | Model Size | Tokens | Time | Quality | Cost |
|-----------|-----------|--------|------|---------|------|
| Classification × 6 | 3B | 203 | 12.2s | 100% | $0.00 |
| Planning × 2 | 7B | 1,027 | 11.6s | 100% | $0.00 |
| Code gen × 3 | 12B | 2,106 | 52.3s | 100% | $0.00 |
| Full chain × 1 | 3B→7B→12B | 856 | 22.7s | 100% | $0.00 |

Total: 3,336 tokens, 75.99s, 43.9 tok/s average, **$0.00 total cost**.

---

## SECTION 4B: AGENTIC WORKFLOW PATTERNS TO IDENTIFY

Before optimizing, identify which patterns exist in your workflow. Each pattern
has a distinct fix — applying the wrong fix wastes time.

### Pattern 1: Long Context Accumulation

**Symptom**: Turn count grows linearly even for simple tasks. Token usage per
turn increases over time.

**Detection**: Plot `tokens_per_turn` over a session. If it increases by >20%
from turn 1 to turn N, you have context accumulation.

**Fix**: Implement decaying memory — keep only the most recent 5 turns and
any turns that scored above a relevance threshold (0.7):

```java
public List<Turn> pruneContext(List<Turn> history, int keepRecent, double threshold) {
    if (history.size() <= keepRecent) return history;
    
    var result = new ArrayList<Turn>();
    // Always keep system prompt (turn 0)
    result.add(history.get(0));
    // Keep high-relevance older turns
    for (int i = 1; i < history.size() - keepRecent; i++) {
        if (history.get(i).relevanceScore() >= threshold) {
            result.add(history.get(i));
        }
    }
    // Always keep most recent N turns
    int start = Math.max(1, history.size() - keepRecent);
    result.addAll(history.subList(start, history.size()));
    return result;
}
```

### Pattern 2: Tool Call Loops

**Symptom**: Agent makes the same tool call 3+ times in succession with
identical parameters. Often caused by a tool returning an error the agent
can't parse.

**Detection**: Hash each tool call (name + params). If same hash appears
3 times within 30 seconds, it's a loop.

**Fix**: Deduplication window with escalation:

```java
public boolean isToolCallLoop(String toolName, String params) {
    String hash = sha256(toolName + params);
    long now = System.currentTimeMillis();
    
    var recent = toolCallLog.computeIfAbsent(hash, k -> new ArrayList<>());
    recent.add(now);
    // Prune calls older than 30s
    recent.removeIf(t -> now - t > 30_000);
    
    if (recent.size() >= 3) {
        // Loop detected — inject error explanation into context
        return true; // Caller should: skip tool, add explanation, continue
    }
    return false;
}
```

### Pattern 3: Incomplete Task Retry Storm

**Symptom**: Agent fails a task, retries immediately, fails again, retries...
resulting in exponential token waste.

**Detection**: Count retries per task_id. If retries > 3 with no progress
(same error message), it's a retry storm.

**Fix**: Checkpointing + graduated backoff:

```java
public RetryDecision shouldRetry(String taskId, String error, int attempt) {
    if (attempt >= 3) {
        return RetryDecision.ABORT_AND_REPORT;
    }
    
    // Check if error is identical to previous attempt
    String prevError = lastErrors.get(taskId);
    if (error.equals(prevError)) {
        return RetryDecision.ABORT_AND_ESCALATE; // Same error twice = structural problem
    }
    
    lastErrors.put(taskId, error);
    long delay = (long)(1000 * Math.pow(2, attempt)); // 1s, 2s, 4s
    return RetryDecision.retryAfter(delay);
}
```

### Pattern 4: Context Window Overflow

**Symptom**: Model starts producing truncated, incoherent, or repetitive output
mid-task. Often silent — no explicit error.

**Detection**: Track cumulative tokens per session. Alert at 80% of model's
context window:

| Model | Context Window | Alert Threshold (80%) |
|-------|---------------|----------------------|
| GPT-4o | 128K | 102,400 tokens |
| Claude Sonnet | 200K | 160,000 tokens |
| Gemini Flash | 1M | 800,000 tokens |
| Llama 3.2 (local) | 8K | 6,400 tokens |
| Mistral Nemo (local) | 128K | 102,400 tokens |

**Fix**: Sliding window with summarization at threshold:

```java
if (sessionTokenCount > contextWindow * 0.8) {
    // Summarize older turns, keep recent 5
    String summary = compress(olderTurns, "summarize");
    context = List.of(systemPrompt, summaryTurn(summary), ...recentTurns);
    sessionTokenCount = estimateTokens(context);
}
```

### Pattern 5: Phase Boundary Violations

**Symptom**: Agent in Phase 2 modifies files that were supposed to be finalized
in Phase 1, causing merge conflicts or regressions.

**Detection**: Track file modification sets per phase. If Phase N modifies
a file from Phase N-1's set, it's a boundary violation.

**Fix**: File locking with phase manifests:

```java
public boolean canModify(String file, int currentPhase) {
    Integer lockedByPhase = fileLocks.get(file);
    if (lockedByPhase != null && lockedByPhase < currentPhase) {
        log.warn("File {} locked by Phase {} — cannot modify in Phase {}",
                 file, lockedByPhase, currentPhase);
        return false;
    }
    return true;
}

public void finalizePhase(int phase, Set<String> modifiedFiles) {
    for (String file : modifiedFiles) {
        fileLocks.put(file, phase);
    }
}
```

---

## SECTION 4C: MULTI-PROVIDER FAILOVER CHAIN

For cost-effective agentic AI, chain providers from cheapest to most expensive.
Only escalate when the cheaper provider genuinely can't handle the task.

### Optimal Provider Chain

```
Tier 1: LOCAL MODELS (cost: $0.00)
  ├── Ollama (llama3.2, mistral, codellama)
  ├── LM Studio
  └── Any local GGUF/GGML model
  Failover trigger: Model not loaded, VRAM full, or task too complex
                    for model size

Tier 2: FREE API TIERS (cost: $0.00, rate limited)
  ├── Google Gemini (flash-lite: 20 RPD, flash: 15 RPD)
  ├── GitHub Models (15 RPM, 150 RPD)
  ├── Hugging Face Inference (rate varies)
  └── Groq (free tier)
  Failover trigger: 429 rate limit, daily quota exhausted,
                    or response quality < 80%

Tier 3: PAID API TIERS (cost: $0.001-0.075/1K tokens)
  ├── OpenAI GPT-4o-mini ($0.15/$0.60 per MTok) — best value
  ├── Anthropic Claude Haiku ($0.25/$1.25 per MTok) — fast
  ├── Google Gemini Pro ($1.25/$5.00 per MTok) — balanced
  ├── Anthropic Claude Sonnet ($3/$15 per MTok) — strong
  └── OpenAI GPT-4o ($2.50/$10.00 per MTok) — powerful
  Failover trigger: Task completion rate < 80%, or critical path

Tier 4: PREMIUM (cost: $0.015-0.075/1K tokens)
  ├── Anthropic Claude Opus ($15/$75 per MTok) — best reasoning
  └── OpenAI o1 (varies) — best for math/logic
  Failover trigger: Only for novel algorithm design,
                    security-critical analysis
```

### Failover Implementation

```java
public class ProviderChain {
    
    private final List<Provider> chain;
    private final Map<String, Integer> failureCounts = new ConcurrentHashMap<>();
    
    public ProviderChain(List<Provider> providers) {
        this.chain = providers;
    }
    
    public Response call(String prompt, String taskType) {
        for (Provider p : chain) {
            // Skip if circuit is open for this provider
            if (failureCounts.getOrDefault(p.name(), 0) >= 3) {
                continue; // Skip to next tier
            }
            
            try {
                Response resp = p.call(prompt, taskType);
                failureCounts.put(p.name(), 0); // Reset on success
                return resp;
            } catch (RateLimitException e) {
                failureCounts.merge(p.name(), 1, Integer::sum);
                // Continue to next provider
            } catch (QualityException e) {
                // Model answered but quality too low — escalate
                failureCounts.merge(p.name(), 1, Integer::sum);
            }
        }
        throw new AllProvidersExhaustedException();
    }
    
    /** Reset failure counts (call periodically, e.g., every 5 minutes). */
    public void resetCircuits() {
        failureCounts.clear();
    }
}
```

---

## SECTION 5: RUNNING THE JAVA BENCHMARK

### Build & Run

```bash
# Compile (Java 17+)
javac -d out src/main/java/dev/speckit/benchmark/ApiBenchmark.java

# Run against local Ollama (free, no API key needed)
java -cp out dev.speckit.benchmark.ApiBenchmark \
  --provider ollama --model llama3.2:3b --passes 3

# Run against Google Gemini (free tier)
java -cp out dev.speckit.benchmark.ApiBenchmark \
  --provider google --model gemini-2.5-flash-lite \
  --api-key $GEMINI_API_KEY --safety-first

# Discover rate limits for your API key
java -cp out dev.speckit.benchmark.ApiBenchmark \
  --provider google --discover-limits --api-key $GEMINI_API_KEY

# Run against OpenAI
java -cp out dev.speckit.benchmark.ApiBenchmark \
  --provider openai --model gpt-4o-mini \
  --api-key $OPENAI_API_KEY --passes 3 --safety-first
```

### Expected Output

```
  ╔══════════════════════════════════════════════════╗
  ║       API BENCHMARK SUITE v1.0.0                 ║
  ║       Spec-Kit Aligned · Safety First           ║
  ╚══════════════════════════════════════════════════╝

  ── PRE-FLIGHT SAFETY CHECK ════════════════════════════
  [1/5] Hardware:  8 cores, 16384 MB RAM, 250000 MB disk
  [2/5] Endpoint:  http://127.0.0.1:11434/api/generate
         Status: 200 OK
  [3/5] API Key:   Not required (local Ollama)
  [4/5] Output:    ./benchmark-results
  [5/5] Rate Plan: ollama (est. 999 RPM)
  ═══════════════════════════════════════════════════════

  ── Pass 1/3: WARMUP ─────────────────────────────
    ✓  423 ms   28 tok   66.2 tok/s
    ✓  312 ms   15 tok   48.1 tok/s
    ...

  ── Pass 2/3: MEASURE ────────────────────────────
    ✓  198 ms   28 tok  141.4 tok/s
    ...

  ── Pass 3/3: VERIFY ─────────────────────────────
    ✓  205 ms   30 tok  146.3 tok/s
    ...

  ── BENCHMARK RESULTS ════════════════════════════
  Total Requests:     15
  Successful:         15 (100.0%)
  Rate Limited:       0
  Errors:             0

  ── MEASURE ──
    Avg Latency:  215 ms
    P50 Latency:  198 ms
    P95 Latency:  342 ms
    Avg tok/s:    138.5
    Est. Cost:    $0.000000

  Stability Drift: 4.2% (stable ✓)
```

---

## SECTION 6: ALGORITHM REFERENCE

### Exponential Backoff with Jitter

```
delay = base × multiplier^attempt + random(0, jitter × base × multiplier^attempt)
cap at 60 seconds

Example (base=1s, multiplier=2, jitter=0.3):
  Attempt 0: 1.0s + rand(0, 0.3s) = ~1.15s
  Attempt 1: 2.0s + rand(0, 0.6s) = ~2.30s
  Attempt 2: 4.0s + rand(0, 1.2s) = ~4.60s
  Attempt 3: 8.0s + rand(0, 2.4s) = ~9.20s
  Attempt 4: 16.0s + rand(0, 4.8s) = ~18.4s
  Attempt 5: 32.0s + rand(0, 9.6s) = ~36.8s (capped at 60s)
```

### Sliding Window Rate Counter

```
Maintain a deque of request timestamps.
On each request:
  1. Remove all timestamps older than 60 seconds
  2. If deque.size() >= RPM limit → reject (or wait)
  3. Otherwise → add current timestamp, allow request
  
This naturally handles burst + sustained workloads.
```

### Circuit Breaker Pattern

```
CLOSED  → Normal operation. Count consecutive failures.
          If failures >= threshold → transition to OPEN.

OPEN    → All requests rejected immediately.
          After timeout → transition to HALF-OPEN.

HALF-OPEN → Allow one test request.
            If success → transition to CLOSED (reset counter).
            If failure → transition back to OPEN.
```

---

## QUICK REFERENCE CARD

```
┌────────────────────────────────────────────────────────────────┐
│ API CONTROL QUICK REFERENCE                                    │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│ MAX TURNS FIX:                                                 │
│   files_per_phase = (max_turns × 0.8) / 2.3                   │
│   For max_turns=50: process ≤ 17 files per phase               │
│                                                                │
│ RATE LIMIT FIX:                                                │
│   delay_between_requests = 60000 / provider_rpm                │
│   Google free:  6000ms   OpenAI std: 1000ms                    │
│   Anthropic:    1200ms   Ollama:     0ms                       │
│                                                                │
│ COST CONTROL:                                                  │
│   Set cost ceiling before any workflow run                     │
│   Track tokens: prompt_tokens + completion_tokens              │
│   Ollama/GitHub Models = $0.00 (prefer for routine tasks)      │
│                                                                │
│ TEMP FILE FIX:                                                 │
│   Use project-local .agent-output/ not system temp             │
│   Ensure directory exists before agent starts                  │
│                                                                │
│ BENCHMARK WORKFLOW:                                            │
│   1. Pre-flight  → validate endpoint, key, disk, memory       │
│   2. Warmup pass → JIT, connection pool, cache prime           │
│   3. Measure pass → primary metrics                            │
│   4. Verify pass → stability check (drift < 10%)              │
│   5. Report      → JSON + CSV to benchmark-results/           │
│                                                                │
│ CIRCUIT BREAKER:                                               │
│   5 consecutive failures → halt all sub-agents                 │
│   Manual reset required to resume                              │
│                                                                │
│ TOKEN REDUCTION (validated — 65.5% avg savings):               │
│   1. Response compression: Large model → Small model → next    │
│      Review: 65.6%  Plan: 71.2%  Code: 56.2%                  │
│   2. Prompt abbreviation: 51.8% BPE savings                   │
│      "authentication" → "auth", "configuration" → "config"     │
│   3. Model downgrade: Use 3B for classify, 7B for plan         │
│      15 tasks at 100% quality, $0.00 total cost                │
│                                                                │
│ AGENTIC PATTERNS TO CHECK:                                     │
│   □ Context accumulation   → tokens_per_turn growing?          │
│   □ Tool call loops        → same call 3x in 30s?             │
│   □ Retry storms           → same error on retry?             │
│   □ Context window overflow → output getting incoherent?       │
│   □ Phase boundary violat. → Phase N editing Phase N-1 files?  │
│                                                                │
│ PROVIDER CHAIN (cheapest first):                               │
│   Local ($0) → Free API ($0) → Paid mini → Paid std → Premium │
│   Escalate only when quality < 80% or task requires it         │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```
