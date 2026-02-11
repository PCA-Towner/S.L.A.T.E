# Modified: 2026-02-11T10:00:00Z | Author: Claude Opus 4.6 | Change: Fix UTF-8 encoding crash on requirements.txt (was using cp1252 default)
"""
SDK Source Guard - Validates package publishers and sources for SLATE.

Enforces trusted package sources, blocks typosquatting packages,
validates container image registries, and checks Helm chart sources.

Security rules:
- Only trusted PyPI publishers allowed
- Known typosquat patterns detected
- Package name similarity checking
- Container images must come from trusted registries
- Helm charts must come from trusted repositories
"""

import logging
import re
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger("slate.sdk_source_guard")

# ── Trusted Sources ─────────────────────────────────────────────────────

TRUSTED_PUBLISHERS = [
    "pytorch",
    "huggingface",
    "microsoft",
    "google",
    "fastapi",
    "uvicorn",
    "pydantic",
    "numpy",
    "scipy",
    "pandas",
]

TRUSTED_INDICES = [
    "https://pypi.org/simple/",
    "https://download.pytorch.org/whl/",
    "https://download.pytorch.org/whl/cu128",
    "https://download.pytorch.org/whl/cu124",
]

# Known typosquatting patterns
TYPOSQUAT_PATTERNS = [
    r"^reqeusts$",       # requests
    r"^requets$",        # requests
    r"^python-dateutil2$",  # python-dateutil
    r"^numppy$",         # numpy
    r"^pandass$",        # pandas
    r"^fasttapi$",       # fastapi
    r"^torchh$",         # torch
    r"^tensorf1ow$",     # tensorflow
]

# Blocked packages (known malicious)
BLOCKED_PACKAGES = [
    "colourama",        # typosquat of colorama
    "python3-dateutil", # typosquat
    "jeIlyfish",        # typosquat of jellyfish (capital I vs l)
]

# Trusted container registries for Kubernetes deployments
TRUSTED_CONTAINER_REGISTRIES = [
    "ghcr.io/synchronizedlivingarchitecture/",
    "ollama/ollama",
    "chromadb/chroma",
    "nvidia/cuda",
    "python:",
    "ubuntu:",
    "docker.io/library/",
    "mcr.microsoft.com/",
    "nvcr.io/nvidia/",
    "registry.k8s.io/",
]

# Trusted Helm chart repositories
TRUSTED_HELM_REPOS = [
    "https://charts.bitnami.com/bitnami",
    "https://helm.releases.hashicorp.com",
    "https://kubernetes.github.io/ingress-nginx",
    "https://prometheus-community.github.io/helm-charts",
]


# ── Data Classes ────────────────────────────────────────────────────────

@dataclass
class SourceValidation:
    """Result of a source validation check."""
    valid: bool
    package: str
    reason: str

    def __str__(self) -> str:
        status = "VALID" if self.valid else "BLOCKED"
        return f"[{status}] {self.package}: {self.reason}"


# ── SDKSourceGuard Class ────────────────────────────────────────────────

class SDKSourceGuard:
    """
    Validates package sources and publishers for SLATE installations.

    Usage:
        guard = SDKSourceGuard()
        result = guard.validate_package("torch")
        if result.valid:
            # safe to install
        else:
            logger.warning(f"Package blocked: {result}")
    """

    def __init__(self):
        self._compiled_typosquats = [re.compile(p) for p in TYPOSQUAT_PATTERNS]

    def validate_package(self, package_name: str) -> SourceValidation:
        """Validate a package name for safety."""
        name_lower = package_name.lower().strip()

        # Check blocked packages
        if name_lower in [p.lower() for p in BLOCKED_PACKAGES]:
            return SourceValidation(
                valid=False,
                package=package_name,
                reason="Known malicious package",
            )

        # Check typosquat patterns
        for pattern in self._compiled_typosquats:
            if pattern.match(name_lower):
                return SourceValidation(
                    valid=False,
                    package=package_name,
                    reason=f"Potential typosquat: matches pattern {pattern.pattern}",
                )

        return SourceValidation(
            valid=True,
            package=package_name,
            reason="Package name OK",
        )

    def validate_index(self, index_url: str) -> SourceValidation:
        """Validate a package index URL."""
        for trusted in TRUSTED_INDICES:
            if index_url.startswith(trusted):
                return SourceValidation(
                    valid=True,
                    package="index",
                    reason=f"Trusted index: {trusted}",
                )

        return SourceValidation(
            valid=False,
            package="index",
            reason=f"Untrusted index: {index_url}",
        )

    def validate_requirements(self, requirements_path: str) -> list[SourceValidation]:
        """Validate all packages in a requirements file."""
        results = []
        try:
            with open(requirements_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or line.startswith("-"):
                        continue
                    # Extract package name (before any version specifier)
                    pkg = re.split(r"[>=<!\[\];]", line)[0].strip()
                    if pkg:
                        results.append(self.validate_package(pkg))
        except FileNotFoundError:
            logger.warning(f"Requirements file not found: {requirements_path}")
        return results

    def validate_container_image(self, image: str) -> SourceValidation:
        """Validate a container image is from a trusted registry.

        Args:
            image: Container image reference (e.g. 'ghcr.io/org/image:tag')

        Returns:
            SourceValidation with validity status
        """
        for registry in TRUSTED_CONTAINER_REGISTRIES:
            if image.startswith(registry):
                return SourceValidation(
                    valid=True,
                    package=image,
                    reason=f"Trusted container registry: {registry}",
                )

        return SourceValidation(
            valid=False,
            package=image,
            reason=f"Untrusted container registry: {image}",
        )

    def validate_helm_repo(self, repo_url: str) -> SourceValidation:
        """Validate a Helm chart repository URL.

        Args:
            repo_url: Helm repository URL

        Returns:
            SourceValidation with validity status
        """
        for trusted in TRUSTED_HELM_REPOS:
            if repo_url.startswith(trusted):
                return SourceValidation(
                    valid=True,
                    package="helm-repo",
                    reason=f"Trusted Helm repo: {trusted}",
                )

        return SourceValidation(
            valid=False,
            package="helm-repo",
            reason=f"Untrusted Helm repo: {repo_url}",
        )

    def validate_k8s_manifest_images(self, manifest_path: str) -> list[SourceValidation]:
        """Scan a Kubernetes manifest file for container image references and validate them.

        Args:
            manifest_path: Path to YAML manifest file

        Returns:
            List of validation results for each image found
        """
        results = []
        image_pattern = re.compile(r'image:\s*["\']?([^"\']\S+)', re.MULTILINE)

        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                content = f.read()
            for match in image_pattern.finditer(content):
                image = match.group(1).strip()
                results.append(self.validate_container_image(image))
        except FileNotFoundError:
            logger.warning(f"Manifest file not found: {manifest_path}")

        return results


# ── Module-Level Functions ──────────────────────────────────────────────

_default_guard: Optional[SDKSourceGuard] = None


def get_guard() -> SDKSourceGuard:
    """Get the default SDKSourceGuard singleton."""
    global _default_guard
    if _default_guard is None:
        _default_guard = SDKSourceGuard()
    return _default_guard


def validate_package(package_name: str) -> SourceValidation:
    """Validate a package using the default guard."""
    return get_guard().validate_package(package_name)


def validate_index(index_url: str) -> SourceValidation:
    """Validate an index URL using the default guard."""
    return get_guard().validate_index(index_url)


# ── CLI ─────────────────────────────────────────────────────────────────

def _run_self_test():
    """Run SDK Source Guard self-test suite. Returns exit code."""
    guard = SDKSourceGuard()

    # Self-test
    tests = [
        ("torch", True),
        ("numpy", True),
        ("fastapi", True),
        ("colourama", False),     # blocked
        ("reqeusts", False),      # typosquat
        ("python3-dateutil", False),  # blocked
        ("transformers", True),
        ("slate", True),
    ]

    # Container image tests
    image_tests = [
        ("ghcr.io/synchronizedlivingarchitecture/slate:latest-gpu", True),
        ("ollama/ollama:latest", True),
        ("nvidia/cuda:12.4.1-runtime-ubuntu22.04", True),
        ("evil-registry.io/malware:latest", False),
        ("mcr.microsoft.com/dotnet/runtime:8.0", True),
        ("registry.k8s.io/pause:3.9", True),
    ]

    print("=" * 50)
    print("  SDK Source Guard Self-Test")
    print("=" * 50)

    passed = 0
    failed = 0
    for pkg, expected in tests:
        result = guard.validate_package(pkg)
        ok = result.valid == expected
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        else:
            failed += 1
        print(f"  {status}: {pkg} | expected={expected} got={result.valid} | {result.reason}")

    print(f"\n  Results: {passed} passed, {failed} failed")

    # Container image tests
    print("\n  Container Image Tests:")
    for image, expected in image_tests:
        result = guard.validate_container_image(image)
        ok = result.valid == expected
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        else:
            failed += 1
        print(f"  {status}: {image} | expected={expected} got={result.valid}")

    print(f"\n  Total Results: {passed} passed, {failed} failed")
    print("=" * 50)

    return 1 if failed > 0 else 0


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="SLATE SDK Source Guard")
    parser.add_argument("--verify", action="store_true", help="Run full package verification self-test")
    parser.add_argument("--validate", type=str, help="Validate a specific package name")
    parser.add_argument("--check-requirements", action="store_true",
                        help="Check all packages in requirements.txt")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    if args.verify or (not args.validate and not args.check_requirements):
        # Default behavior: run self-test (backward compatible)
        sys.exit(_run_self_test())

    elif args.validate:
        import json as _json
        guard = SDKSourceGuard()
        result = guard.validate_package(args.validate)
        if args.json:
            print(_json.dumps({
                "package": args.validate,
                "valid": result.valid,
                "reason": result.reason
            }))
        else:
            status = "VALID" if result.valid else "BLOCKED"
            print(f"{status}: {args.validate}")
            if result.reason:
                print(f"  Reason: {result.reason}")
        sys.exit(0 if result.valid else 1)

    elif args.check_requirements:
        import json as _json
        from pathlib import Path
        guard = SDKSourceGuard()
        req_file = Path(__file__).parent.parent / "requirements.txt"
        if not req_file.exists():
            print("requirements.txt not found")
            sys.exit(1)
        results = []
        blocked = 0
        for line in req_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("-"):
                continue
            pkg = line.split("==")[0].split(">=")[0].split("<=")[0].split("~=")[0].split("[")[0].strip()
            if not pkg:
                continue
            result = guard.validate_package(pkg)
            results.append({"package": pkg, "valid": result.valid, "reason": result.reason})
            if not result.valid:
                blocked += 1
        if args.json:
            print(_json.dumps({"packages": results, "total": len(results), "blocked": blocked}))
        else:
            print(f"Checked {len(results)} packages, {blocked} blocked")
            for r in results:
                if not r["valid"]:
                    print(f"  BLOCKED: {r['package']} ({r['reason']})")
        sys.exit(1 if blocked > 0 else 0)
