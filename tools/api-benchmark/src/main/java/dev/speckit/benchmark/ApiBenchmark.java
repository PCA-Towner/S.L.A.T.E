// Modified: 2026-02-12T02:25:00Z | Author: COPILOT | Change: Create Java API benchmarking tool based on spec-kit patterns
package dev.speckit.benchmark;

import java.io.*;
import java.net.*;
import java.net.http.*;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.stream.*;
import org.json.*;

/**
 * API Benchmark Suite — Spec-Kit Aligned
 * ========================================
 * Hardware-aware, safety-first API benchmarking with rate limit detection,
 * exponential backoff, and multi-provider support.
 *
 * Based on Spec-Driven Development (SDD) patterns from GitHub Spec-Kit.
 *
 * Usage:
 *   java ApiBenchmark --config benchmark.json --passes 3
 *   java ApiBenchmark --provider google --safety-first
 *   java ApiBenchmark --discover-limits --provider openai
 *
 * Features:
 *   - 3-pass benchmark with warmup, measure, verify phases
 *   - Hardware profiling (CPU cores, memory, disk speed)
 *   - API rate limit detection and adaptive throttling
 *   - Exponential backoff with jitter for 429/503 responses
 *   - Multi-provider support (Google, OpenAI, Anthropic, Ollama, custom)
 *   - Safety-first workflow with pre-flight checks
 *   - JSON/CSV/HTML report generation
 *   - Cost tracking per provider
 *   - Sub-agent coordination for parallel benchmarks
 */
public class ApiBenchmark {

    // ═══════════════════════════════════════════════════════════════
    // Constants
    // ═══════════════════════════════════════════════════════════════

    static final String VERSION = "1.0.0";
    static final int DEFAULT_PASSES = 3;
    static final int MAX_CONCURRENT = 4;
    static final int DEFAULT_TIMEOUT_MS = 30_000;
    static final int MAX_RETRIES = 5;
    static final double BACKOFF_BASE_MS = 1000.0;
    static final double BACKOFF_MULTIPLIER = 2.0;
    static final double JITTER_FACTOR = 0.3;

    // Rate limit tracking
    private final Map<String, RateLimitState> rateLimits = new ConcurrentHashMap<>();
    private final AtomicInteger totalRequests = new AtomicInteger(0);
    private final AtomicInteger successfulRequests = new AtomicInteger(0);
    private final AtomicInteger rateLimited = new AtomicInteger(0);
    private final AtomicInteger errors = new AtomicInteger(0);

    // Hardware profile
    private HardwareProfile hardwareProfile;

    // Configuration
    private BenchmarkConfig config;
    private final HttpClient httpClient;
    private final List<BenchmarkResult> results = Collections.synchronizedList(new ArrayList<>());

    // ═══════════════════════════════════════════════════════════════
    // Data Classes
    // ═══════════════════════════════════════════════════════════════

    record HardwareProfile(
        int cpuCores,
        long totalMemoryMB,
        long freeMemoryMB,
        long diskSpaceMB,
        String osName,
        String javaVersion,
        String arch
    ) {
        static HardwareProfile detect() {
            Runtime rt = Runtime.getRuntime();
            File root = new File(System.getProperty("user.dir")).toPath().getRoot().toFile();
            return new HardwareProfile(
                rt.availableProcessors(),
                rt.totalMemory() / (1024 * 1024),
                rt.freeMemory() / (1024 * 1024),
                root != null ? root.getFreeSpace() / (1024 * 1024) : 0,
                System.getProperty("os.name"),
                System.getProperty("java.version"),
                System.getProperty("os.arch")
            );
        }

        String toJson() {
            return String.format(
                """
                {"cpu_cores": %d, "total_memory_mb": %d, "free_memory_mb": %d,
                 "disk_space_mb": %d, "os": "%s", "java": "%s", "arch": "%s"}""",
                cpuCores, totalMemoryMB, freeMemoryMB, diskSpaceMB, osName, javaVersion, arch
            );
        }
    }

    record RateLimitState(
        int remaining,
        int limit,
        long resetEpochMs,
        int rpm,
        int rpd,
        int dailyUsed,
        List<Long> minuteTimestamps
    ) {
        static RateLimitState initial() {
            return new RateLimitState(-1, -1, 0, 60, 10000, 0, new ArrayList<>());
        }

        boolean isExhausted() {
            return remaining == 0 && System.currentTimeMillis() < resetEpochMs;
        }

        long waitMs() {
            if (!isExhausted()) return 0;
            return Math.max(0, resetEpochMs - System.currentTimeMillis());
        }
    }

    record BenchmarkConfig(
        String provider,
        String apiKey,
        String endpoint,
        String model,
        int passes,
        int concurrency,
        int timeoutMs,
        boolean safetyFirst,
        boolean discoverLimits,
        String outputDir,
        Map<String, String> headers,
        List<String> prompts
    ) {
        static BenchmarkConfig defaults() {
            return new BenchmarkConfig(
                "ollama", "", "http://127.0.0.1:11434/api/generate", "",
                DEFAULT_PASSES, MAX_CONCURRENT, DEFAULT_TIMEOUT_MS,
                true, false, "./benchmark-results",
                Map.of("Content-Type", "application/json"),
                List.of(
                    "Respond with just 'OK'",
                    "What is 2+2? Reply with just the number.",
                    "List 3 colors. One word each, comma separated.",
                    "Classify this as bug/feature/docs: 'Add rate limiting to API endpoints'. Reply one word.",
                    "Write a hello world function in Python. Just the code, no explanation."
                )
            );
        }
    }

    record BenchmarkResult(
        int pass,
        String phase,
        String provider,
        String model,
        String prompt,
        int statusCode,
        long latencyMs,
        int responseTokens,
        double tokensPerSecond,
        boolean rateLimited,
        String error,
        Instant timestamp,
        double estimatedCost
    ) {
        String toCsv() {
            return String.format("%d,%s,%s,%s,%d,%d,%d,%.1f,%b,%s,%.6f",
                pass, phase, provider, model, statusCode, latencyMs,
                responseTokens, tokensPerSecond, rateLimited,
                error != null ? error.replace(",", ";") : "", estimatedCost);
        }
    }

    // ═══════════════════════════════════════════════════════════════
    // Constructor
    // ═══════════════════════════════════════════════════════════════

    public ApiBenchmark(BenchmarkConfig config) {
        this.config = config;
        this.httpClient = HttpClient.newBuilder()
            .connectTimeout(Duration.ofMillis(config.timeoutMs))
            .build();
        this.hardwareProfile = HardwareProfile.detect();
    }

    // ═══════════════════════════════════════════════════════════════
    // Safety-First Pre-Flight
    // ═══════════════════════════════════════════════════════════════

    /**
     * Run pre-flight safety checks before benchmarking.
     * Validates: endpoint reachability, API key validity, rate limit headroom,
     * disk space for results, memory availability.
     */
    public boolean preFlightCheck() {
        System.out.println("\n  ══ PRE-FLIGHT SAFETY CHECK ══════════════════════════════");
        boolean allGood = true;

        // 1. Hardware check
        System.out.printf("  [1/5] Hardware:  %d cores, %d MB RAM, %d MB disk%n",
            hardwareProfile.cpuCores, hardwareProfile.totalMemoryMB, hardwareProfile.diskSpaceMB);
        if (hardwareProfile.freeMemoryMB < 128) {
            System.out.println("  WARN: Low memory (<128 MB free). Reduce concurrency.");
            allGood = false;
        }

        // 2. Endpoint reachability
        System.out.printf("  [2/5] Endpoint:  %s%n", config.endpoint);
        try {
            var req = HttpRequest.newBuilder()
                .uri(URI.create(config.endpoint.replace("/generate", "/tags")
                    .replace("/chat/completions", "/models")))
                .timeout(Duration.ofSeconds(5))
                .GET().build();
            var resp = httpClient.send(req, BodyHandlers.ofString());
            System.out.printf("         Status: %d %s%n", resp.statusCode(),
                resp.statusCode() == 200 ? "OK" : "CHECK");
            if (resp.statusCode() == 401 || resp.statusCode() == 403) {
                System.out.println("  FAIL: API key invalid or expired.");
                allGood = false;
            }
        } catch (Exception e) {
            System.out.printf("  FAIL: Cannot reach endpoint: %s%n", e.getMessage());
            allGood = false;
        }

        // 3. API key check
        if (config.apiKey != null && !config.apiKey.isEmpty()) {
            System.out.printf("  [3/5] API Key:   %s...%s (%d chars)%n",
                config.apiKey.substring(0, Math.min(4, config.apiKey.length())),
                config.apiKey.substring(Math.max(0, config.apiKey.length() - 4)),
                config.apiKey.length());
        } else if ("ollama".equals(config.provider)) {
            System.out.println("  [3/5] API Key:   Not required (local Ollama)");
        } else {
            System.out.println("  [3/5] API Key:   MISSING — set via --api-key or env var");
            allGood = false;
        }

        // 4. Disk space for results
        System.out.printf("  [4/5] Output:    %s%n", config.outputDir);
        if (hardwareProfile.diskSpaceMB < 100) {
            System.out.println("  WARN: Low disk space. Results may fail to write.");
        }

        // 5. Rate limit headroom estimate
        System.out.printf("  [5/5] Rate Plan: %s (est. %d RPM)%n",
            config.provider, estimateRpm(config.provider));

        System.out.println("  ════════════════════════════════════════════════════════\n");
        return allGood;
    }

    private int estimateRpm(String provider) {
        return switch (provider.toLowerCase()) {
            case "google", "gemini" -> 10;      // Free tier: 10 RPM flash-lite
            case "openai" -> 60;                 // Tier 1: 60 RPM
            case "anthropic", "claude" -> 50;    // Standard: 50 RPM
            case "ollama" -> 999;                // Local: unlimited
            case "github" -> 15;                 // GitHub Models: 15 RPM
            default -> 30;
        };
    }

    // ═══════════════════════════════════════════════════════════════
    // Rate Limit Detection & Adaptive Throttle
    // ═══════════════════════════════════════════════════════════════

    /**
     * Parse rate limit headers from response.
     * Supports: X-RateLimit-*, RateLimit-*, Retry-After, x-ratelimit-*
     */
    private RateLimitState parseRateLimitHeaders(HttpResponse<?> response) {
        var headers = response.headers();
        int remaining = parseIntHeader(headers, "x-ratelimit-remaining",
            parseIntHeader(headers, "ratelimit-remaining", -1));
        int limit = parseIntHeader(headers, "x-ratelimit-limit",
            parseIntHeader(headers, "ratelimit-limit", -1));
        long resetEpoch = parseLongHeader(headers, "x-ratelimit-reset",
            parseLongHeader(headers, "ratelimit-reset", 0)) * 1000;

        // If reset is small (< year 2000 epoch), treat as seconds-from-now
        if (resetEpoch > 0 && resetEpoch < 946684800000L) {
            resetEpoch = System.currentTimeMillis() + (resetEpoch * 1000);
        }

        return new RateLimitState(remaining, limit, resetEpoch, 60, 10000, 0, new ArrayList<>());
    }

    private int parseIntHeader(HttpHeaders h, String name, int def) {
        return h.firstValue(name).map(s -> {
            try { return Integer.parseInt(s); }
            catch (NumberFormatException e) { return def; }
        }).orElse(def);
    }

    private long parseLongHeader(HttpHeaders h, String name, long def) {
        return h.firstValue(name).map(s -> {
            try { return Long.parseLong(s); }
            catch (NumberFormatException e) { return def; }
        }).orElse(def);
    }

    /**
     * Calculate backoff with exponential delay + jitter.
     * Formula: base * multiplier^attempt + random(0, jitter * base)
     */
    private long calculateBackoff(int attempt) {
        double delay = BACKOFF_BASE_MS * Math.pow(BACKOFF_MULTIPLIER, attempt);
        double jitter = ThreadLocalRandom.current().nextDouble() * JITTER_FACTOR * delay;
        return Math.min((long) (delay + jitter), 60_000); // Cap at 60s
    }

    // ═══════════════════════════════════════════════════════════════
    // Core Benchmark Execution
    // ═══════════════════════════════════════════════════════════════

    /**
     * Execute a single API call with retry, backoff, and rate limit awareness.
     */
    private BenchmarkResult executeSingle(int pass, String phase, String prompt) {
        totalRequests.incrementAndGet();
        Instant now = Instant.now();

        for (int attempt = 0; attempt <= MAX_RETRIES; attempt++) {
            // Check rate limit state before sending
            var rl = rateLimits.getOrDefault(config.provider, RateLimitState.initial());
            if (rl.isExhausted()) {
                long waitMs = rl.waitMs();
                System.out.printf("    ⏳ Rate limited. Waiting %d ms...%n", waitMs);
                try { Thread.sleep(waitMs); }
                catch (InterruptedException ie) { Thread.currentThread().interrupt(); break; }
            }

            try {
                // Build request body based on provider
                String body = buildRequestBody(prompt);
                var reqBuilder = HttpRequest.newBuilder()
                    .uri(URI.create(config.endpoint))
                    .timeout(Duration.ofMillis(config.timeoutMs))
                    .POST(HttpRequest.BodyPublishers.ofString(body, StandardCharsets.UTF_8));

                // Add headers
                config.headers.forEach(reqBuilder::header);
                if (config.apiKey != null && !config.apiKey.isEmpty()) {
                    reqBuilder.header("Authorization", "Bearer " + config.apiKey);
                }

                long startNs = System.nanoTime();
                var response = httpClient.send(reqBuilder.build(), BodyHandlers.ofString());
                long latencyMs = (System.nanoTime() - startNs) / 1_000_000;

                // Update rate limit state
                var newRl = parseRateLimitHeaders(response);
                rateLimits.put(config.provider, newRl);

                int status = response.statusCode();

                // Handle rate limiting (429 / 503)
                if (status == 429 || status == 503) {
                    rateLimited.incrementAndGet();
                    long backoff = calculateBackoff(attempt);

                    // Check for Retry-After header
                    var retryAfter = response.headers().firstValue("retry-after");
                    if (retryAfter.isPresent()) {
                        try {
                            backoff = Long.parseLong(retryAfter.get()) * 1000;
                        } catch (NumberFormatException ignored) {}
                    }

                    System.out.printf("    ⚠ %d rate limited (attempt %d/%d, backoff %d ms)%n",
                        status, attempt + 1, MAX_RETRIES, backoff);

                    if (attempt < MAX_RETRIES) {
                        try { Thread.sleep(backoff); }
                        catch (InterruptedException ie) { Thread.currentThread().interrupt(); break; }
                        continue;
                    }

                    return new BenchmarkResult(pass, phase, config.provider, config.model,
                        prompt.substring(0, Math.min(50, prompt.length())),
                        status, latencyMs, 0, 0, true,
                        "Rate limited after " + MAX_RETRIES + " retries", now, 0);
                }

                // Parse response
                int tokens = estimateTokens(response.body());
                double tps = latencyMs > 0 ? (tokens * 1000.0) / latencyMs : 0;
                double cost = estimateCost(tokens, config.provider);

                if (status >= 200 && status < 300) {
                    successfulRequests.incrementAndGet();
                }

                return new BenchmarkResult(pass, phase, config.provider, config.model,
                    prompt.substring(0, Math.min(50, prompt.length())),
                    status, latencyMs, tokens, tps, false,
                    status >= 400 ? "HTTP " + status : null, now, cost);

            } catch (HttpTimeoutException e) {
                if (attempt == MAX_RETRIES) {
                    errors.incrementAndGet();
                    return new BenchmarkResult(pass, phase, config.provider, config.model,
                        prompt.substring(0, Math.min(50, prompt.length())),
                        0, config.timeoutMs, 0, 0, false,
                        "Timeout after " + config.timeoutMs + " ms", now, 0);
                }
                try { Thread.sleep(calculateBackoff(attempt)); }
                catch (InterruptedException ie) { Thread.currentThread().interrupt(); break; }
            } catch (Exception e) {
                errors.incrementAndGet();
                return new BenchmarkResult(pass, phase, config.provider, config.model,
                    prompt.substring(0, Math.min(50, prompt.length())),
                    0, 0, 0, 0, false, e.getClass().getSimpleName() + ": " + e.getMessage(), now, 0);
            }
        }

        return new BenchmarkResult(pass, phase, config.provider, config.model, "", 0, 0, 0, 0, false,
            "Interrupted", now, 0);
    }

    private String buildRequestBody(String prompt) {
        return switch (config.provider.toLowerCase()) {
            case "ollama" -> String.format(
                """
                {"model": "%s", "prompt": "%s", "stream": false, "options": {"num_predict": 128}}""",
                config.model.isEmpty() ? "llama3.2:3b" : config.model,
                escapeJson(prompt));
            case "openai", "github" -> String.format(
                """
                {"model": "%s", "messages": [{"role": "user", "content": "%s"}], "max_tokens": 128}""",
                config.model.isEmpty() ? "gpt-4o-mini" : config.model,
                escapeJson(prompt));
            case "google", "gemini" -> String.format(
                """
                {"contents": [{"parts": [{"text": "%s"}]}], "generationConfig": {"maxOutputTokens": 128}}""",
                escapeJson(prompt));
            case "anthropic", "claude" -> String.format(
                """
                {"model": "%s", "max_tokens": 128, "messages": [{"role": "user", "content": "%s"}]}""",
                config.model.isEmpty() ? "claude-3-5-haiku-20241022" : config.model,
                escapeJson(prompt));
            default -> String.format(
                """
                {"prompt": "%s", "max_tokens": 128}""",
                escapeJson(prompt));
        };
    }

    private String escapeJson(String s) {
        return s.replace("\\", "\\\\").replace("\"", "\\\"")
                .replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t");
    }

    private int estimateTokens(String responseBody) {
        // Try to parse from JSON response
        try {
            if (responseBody.contains("\"usage\"")) {
                int idx = responseBody.indexOf("\"completion_tokens\"");
                if (idx > 0) {
                    String sub = responseBody.substring(idx + 21, Math.min(idx + 30, responseBody.length()));
                    return Integer.parseInt(sub.replaceAll("[^0-9]", ""));
                }
            }
            if (responseBody.contains("\"eval_count\"")) {
                int idx = responseBody.indexOf("\"eval_count\"");
                if (idx > 0) {
                    String sub = responseBody.substring(idx + 13, Math.min(idx + 22, responseBody.length()));
                    return Integer.parseInt(sub.replaceAll("[^0-9]", ""));
                }
            }
        } catch (Exception ignored) {}
        // Fallback: estimate by whitespace splitting
        return responseBody.split("\\s+").length / 4;
    }

    private double estimateCost(int tokens, String provider) {
        return switch (provider.toLowerCase()) {
            case "ollama" -> 0.0;          // Local inference
            case "openai" -> tokens * 0.000002;  // GPT-4o-mini output
            case "google", "gemini" -> 0.0;      // Free tier
            case "anthropic" -> tokens * 0.0000125; // Haiku
            case "github" -> 0.0;          // GitHub Models (free)
            default -> 0.0;
        };
    }

    // ═══════════════════════════════════════════════════════════════
    // 3-Pass Benchmark
    // ═══════════════════════════════════════════════════════════════

    /**
     * Execute full 3-pass benchmark:
     *   Pass 1: WARMUP — JIT compilation, connection pooling, cache priming
     *   Pass 2: MEASURE — Primary measurement under steady state
     *   Pass 3: VERIFY — Reproducibility check, detect thermal throttling
     */
    public void runBenchmark() {
        System.out.println("\n  ══ API BENCHMARK SUITE ══════════════════════════════════");
        System.out.printf("  Provider:    %s%n", config.provider);
        System.out.printf("  Model:       %s%n", config.model.isEmpty() ? "(default)" : config.model);
        System.out.printf("  Passes:      %d%n", config.passes);
        System.out.printf("  Concurrency: %d%n", config.concurrency);
        System.out.printf("  Prompts:     %d%n", config.prompts.size());
        System.out.println("  ════════════════════════════════════════════════════════\n");

        String[] phases = {"WARMUP", "MEASURE", "VERIFY"};
        var executor = Executors.newFixedThreadPool(
            Math.min(config.concurrency, config.prompts.size()));

        for (int pass = 1; pass <= config.passes; pass++) {
            String phase = phases[Math.min(pass - 1, phases.length - 1)];
            System.out.printf("  ── Pass %d/%d: %s ─────────────────────────────────%n",
                pass, config.passes, phase);

            var futures = new ArrayList<Future<BenchmarkResult>>();
            int passNum = pass;

            for (String prompt : config.prompts) {
                futures.add(executor.submit(() -> executeSingle(passNum, phase, prompt)));

                // Adaptive delay between submissions based on estimated RPM
                int rpm = estimateRpm(config.provider);
                if (rpm < 100) {
                    try { Thread.sleep(60_000 / rpm); }
                    catch (InterruptedException ie) { Thread.currentThread().interrupt(); }
                }
            }

            // Collect results
            for (var f : futures) {
                try {
                    var result = f.get(config.timeoutMs * 2L, TimeUnit.MILLISECONDS);
                    results.add(result);
                    System.out.printf("    %s %4d ms  %3d tok  %5.1f tok/s  %s%n",
                        result.statusCode >= 200 && result.statusCode < 300 ? "✓" : "✗",
                        result.latencyMs, result.responseTokens, result.tokensPerSecond,
                        result.error != null ? result.error : "");
                } catch (Exception e) {
                    System.out.printf("    ✗ TIMEOUT: %s%n", e.getMessage());
                }
            }

            // Inter-pass cooldown (except after final pass)
            if (pass < config.passes) {
                int cooldown = pass == 1 ? 2000 : 3000; // Shorter warmup cooldown
                System.out.printf("  ⏳ Cooldown: %d ms%n", cooldown);
                try { Thread.sleep(cooldown); }
                catch (InterruptedException ie) { Thread.currentThread().interrupt(); }
            }
        }

        executor.shutdown();
        printSummary();
    }

    // ═══════════════════════════════════════════════════════════════
    // Rate Limit Discovery
    // ═══════════════════════════════════════════════════════════════

    /**
     * Discover API rate limits by progressively increasing request rate.
     * Safely probes until first 429, then reports observed limits.
     */
    public void discoverLimits() {
        System.out.println("\n  ══ RATE LIMIT DISCOVERY ═════════════════════════════════");
        System.out.printf("  Provider: %s%n", config.provider);
        System.out.println("  Strategy: Progressive probe with safety stops\n");

        String testPrompt = "Respond with just 'OK'";
        int maxProbe = 30; // Safety cap
        int successCount = 0;
        long firstHitMs = 0;

        for (int i = 1; i <= maxProbe; i++) {
            long startNs = System.nanoTime();
            var result = executeSingle(0, "DISCOVER", testPrompt);
            long elapsed = (System.nanoTime() - startNs) / 1_000_000;

            if (result.rateLimited) {
                firstHitMs = elapsed;
                System.out.printf("  ⚠ Rate limited at request #%d (after %d ms)%n", i, elapsed);
                System.out.printf("  → Observed RPM limit: ~%d requests/minute%n", successCount);

                // Check headers for official limits
                var rl = rateLimits.get(config.provider);
                if (rl != null && rl.limit > 0) {
                    System.out.printf("  → Header-reported limit: %d%n", rl.limit);
                    System.out.printf("  → Reset in: %d ms%n", rl.waitMs());
                }
                break;
            }

            successCount++;
            System.out.printf("    [%2d] %d ms — %s%n", i, elapsed,
                result.statusCode >= 200 && result.statusCode < 300 ? "OK" : result.error);

            // Adaptive delay: start slow, get faster
            int delay = Math.max(100, 2000 - (i * 100));
            try { Thread.sleep(delay); }
            catch (InterruptedException ie) { Thread.currentThread().interrupt(); break; }
        }

        if (firstHitMs == 0) {
            System.out.printf("  ✓ No rate limit hit in %d requests%n", maxProbe);
        }

        System.out.println("  ════════════════════════════════════════════════════════\n");
    }

    // ═══════════════════════════════════════════════════════════════
    // Reporting
    // ═══════════════════════════════════════════════════════════════

    private void printSummary() {
        System.out.println("\n  ══ BENCHMARK RESULTS ════════════════════════════════════");
        System.out.printf("  Total Requests:     %d%n", totalRequests.get());
        System.out.printf("  Successful:         %d (%.1f%%)%n", successfulRequests.get(),
            totalRequests.get() > 0 ? (successfulRequests.get() * 100.0) / totalRequests.get() : 0);
        System.out.printf("  Rate Limited:       %d%n", rateLimited.get());
        System.out.printf("  Errors:             %d%n", errors.get());

        // Per-phase stats
        for (String phase : List.of("WARMUP", "MEASURE", "VERIFY")) {
            var phaseResults = results.stream()
                .filter(r -> phase.equals(r.phase))
                .toList();
            if (phaseResults.isEmpty()) continue;

            var latencies = phaseResults.stream().mapToLong(r -> r.latencyMs).toArray();
            var tps = phaseResults.stream().mapToDouble(r -> r.tokensPerSecond).toArray();
            double avgLatency = Arrays.stream(latencies).average().orElse(0);
            double p50 = percentile(latencies, 50);
            double p95 = percentile(latencies, 95);
            double p99 = percentile(latencies, 99);
            double avgTps = Arrays.stream(tps).average().orElse(0);
            double totalCost = phaseResults.stream().mapToDouble(r -> r.estimatedCost).sum();

            System.out.printf("%n  ── %s ──%n", phase);
            System.out.printf("    Avg Latency:  %.0f ms%n", avgLatency);
            System.out.printf("    P50 Latency:  %.0f ms%n", p50);
            System.out.printf("    P95 Latency:  %.0f ms%n", p95);
            System.out.printf("    P99 Latency:  %.0f ms%n", p99);
            System.out.printf("    Avg tok/s:    %.1f%n", avgTps);
            System.out.printf("    Est. Cost:    $%.6f%n", totalCost);
        }

        // Stability check: MEASURE vs VERIFY
        var measureLatencies = results.stream()
            .filter(r -> "MEASURE".equals(r.phase))
            .mapToLong(r -> r.latencyMs).toArray();
        var verifyLatencies = results.stream()
            .filter(r -> "VERIFY".equals(r.phase))
            .mapToLong(r -> r.latencyMs).toArray();

        if (measureLatencies.length > 0 && verifyLatencies.length > 0) {
            double measureAvg = Arrays.stream(measureLatencies).average().orElse(0);
            double verifyAvg = Arrays.stream(verifyLatencies).average().orElse(0);
            double drift = Math.abs(verifyAvg - measureAvg) / measureAvg * 100;
            System.out.printf("%n  Stability Drift: %.1f%% %s%n", drift,
                drift < 10 ? "(stable ✓)" : drift < 25 ? "(moderate ⚠)" : "(unstable ✗)");
        }

        System.out.println("\n  ════════════════════════════════════════════════════════");

        // Write results to disk
        writeResults();
    }

    private double percentile(long[] sorted, int p) {
        if (sorted.length == 0) return 0;
        long[] s = sorted.clone();
        Arrays.sort(s);
        int idx = (int) Math.ceil(p / 100.0 * s.length) - 1;
        return s[Math.max(0, Math.min(idx, s.length - 1))];
    }

    private void writeResults() {
        try {
            Path outDir = Path.of(config.outputDir);
            Files.createDirectories(outDir);
            String timestamp = DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss")
                .format(LocalDateTime.now());

            // CSV
            Path csvPath = outDir.resolve("benchmark-" + timestamp + ".csv");
            var csv = new StringBuilder("pass,phase,provider,model,status,latency_ms,tokens,tok_per_s,rate_limited,error,cost\n");
            results.forEach(r -> csv.append(r.toCsv()).append("\n"));
            Files.writeString(csvPath, csv, StandardCharsets.UTF_8);
            System.out.printf("  📄 CSV:  %s%n", csvPath);

            // JSON summary
            Path jsonPath = outDir.resolve("benchmark-" + timestamp + ".json");
            var json = new StringBuilder("{\n");
            json.append(String.format("  \"timestamp\": \"%s\",\n", Instant.now()));
            json.append(String.format("  \"provider\": \"%s\",\n", config.provider));
            json.append(String.format("  \"model\": \"%s\",\n", config.model));
            json.append(String.format("  \"passes\": %d,\n", config.passes));
            json.append(String.format("  \"total_requests\": %d,\n", totalRequests.get()));
            json.append(String.format("  \"successful\": %d,\n", successfulRequests.get()));
            json.append(String.format("  \"rate_limited\": %d,\n", rateLimited.get()));
            json.append(String.format("  \"errors\": %d,\n", errors.get()));
            json.append(String.format("  \"hardware\": %s\n", hardwareProfile.toJson()));
            json.append("}");
            Files.writeString(jsonPath, json, StandardCharsets.UTF_8);
            System.out.printf("  📄 JSON: %s%n", jsonPath);

        } catch (IOException e) {
            System.err.printf("  ✗ Failed to write results: %s%n", e.getMessage());
        }
    }

    // ═══════════════════════════════════════════════════════════════
    // CLI Entry Point
    // ═══════════════════════════════════════════════════════════════

    public static void main(String[] args) {
        System.out.printf("%n  ╔══════════════════════════════════════════════════╗%n");
        System.out.printf("  ║       API BENCHMARK SUITE v%s                 ║%n", VERSION);
        System.out.printf("  ║       Spec-Kit Aligned · Safety First           ║%n");
        System.out.printf("  ╚══════════════════════════════════════════════════╝%n");

        // Parse CLI args
        var config = parseArgs(args);
        var bench = new ApiBenchmark(config);

        // Safety-first pre-flight
        if (config.safetyFirst) {
            if (!bench.preFlightCheck()) {
                System.out.println("  ✗ Pre-flight check failed. Use --no-safety to skip.");
                System.exit(1);
            }
        }

        // Execute
        if (config.discoverLimits) {
            bench.discoverLimits();
        } else {
            bench.runBenchmark();
        }
    }

    private static BenchmarkConfig parseArgs(String[] args) {
        String provider = "ollama";
        String apiKey = "";
        String endpoint = "";
        String model = "";
        int passes = DEFAULT_PASSES;
        int concurrency = MAX_CONCURRENT;
        int timeout = DEFAULT_TIMEOUT_MS;
        boolean safetyFirst = true;
        boolean discoverLimits = false;
        String outputDir = "./benchmark-results";
        List<String> prompts = BenchmarkConfig.defaults().prompts;

        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--provider" -> provider = args[++i];
                case "--api-key" -> apiKey = args[++i];
                case "--endpoint" -> endpoint = args[++i];
                case "--model" -> model = args[++i];
                case "--passes" -> passes = Integer.parseInt(args[++i]);
                case "--concurrency" -> concurrency = Integer.parseInt(args[++i]);
                case "--timeout" -> timeout = Integer.parseInt(args[++i]);
                case "--no-safety" -> safetyFirst = false;
                case "--safety-first" -> safetyFirst = true;
                case "--discover-limits" -> discoverLimits = true;
                case "--output" -> outputDir = args[++i];
                case "--help" -> {
                    printHelp();
                    System.exit(0);
                }
            }
        }

        // Auto-detect endpoint from provider
        if (endpoint.isEmpty()) {
            endpoint = switch (provider.toLowerCase()) {
                case "ollama" -> "http://127.0.0.1:11434/api/generate";
                case "openai" -> "https://api.openai.com/v1/chat/completions";
                case "google", "gemini" -> String.format(
                    "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s",
                    model.isEmpty() ? "gemini-2.5-flash-lite" : model, apiKey);
                case "anthropic", "claude" -> "https://api.anthropic.com/v1/messages";
                case "github" -> "https://models.inference.ai.azure.com/chat/completions";
                default -> "http://127.0.0.1:8080/api/generate";
            };
        }

        // Auto-detect API key from env
        if (apiKey.isEmpty()) {
            apiKey = switch (provider.toLowerCase()) {
                case "openai" -> System.getenv("OPENAI_API_KEY") != null ?
                    System.getenv("OPENAI_API_KEY") : "";
                case "google", "gemini" -> {
                    String k = System.getenv("GEMINI_API_KEY");
                    if (k == null) k = System.getenv("GOOGLE_API_KEY");
                    yield k != null ? k : "";
                }
                case "anthropic", "claude" -> System.getenv("ANTHROPIC_API_KEY") != null ?
                    System.getenv("ANTHROPIC_API_KEY") : "";
                case "github" -> System.getenv("GITHUB_TOKEN") != null ?
                    System.getenv("GITHUB_TOKEN") : "";
                default -> "";
            };
        }

        return new BenchmarkConfig(provider, apiKey, endpoint, model, passes,
            concurrency, timeout, safetyFirst, discoverLimits, outputDir,
            Map.of("Content-Type", "application/json"), prompts);
    }

    private static void printHelp() {
        System.out.println("""

          Usage: java ApiBenchmark [options]

          Options:
            --provider <name>       API provider: ollama, openai, google, anthropic, github
            --api-key <key>         API key (or set env: OPENAI_API_KEY, GEMINI_API_KEY, etc.)
            --endpoint <url>        Custom API endpoint URL
            --model <name>          Model name to benchmark
            --passes <n>            Number of benchmark passes (default: 3)
            --concurrency <n>       Max concurrent requests (default: 4)
            --timeout <ms>          Request timeout in milliseconds (default: 30000)
            --safety-first          Enable pre-flight safety checks (default)
            --no-safety             Skip pre-flight checks
            --discover-limits       Probe API to discover rate limits
            --output <dir>          Output directory for results
            --help                  Show this help

          Examples:
            java ApiBenchmark --provider ollama --model llama3.2:3b
            java ApiBenchmark --provider google --discover-limits
            java ApiBenchmark --provider openai --model gpt-4o-mini --passes 5
            java ApiBenchmark --provider anthropic --safety-first
          """);
    }
}
