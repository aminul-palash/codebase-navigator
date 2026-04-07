#!/usr/bin/env python3
"""
Bootstrap Script — Generate initial documentation from an existing repository.

Usage:
  python scripts/bootstrap.py --repo /path/to/repo --anthropic-key sk-...
"""

import argparse
import sys
import os
import json
from pathlib import Path
import subprocess

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from navigator.llm_engine import LLMEngine
from navigator.doc_writer import DocWriter


def detect_technology_stack(repo_path: str) -> dict:
    """
    Detect technology stack by examining package/dependency files.

    Args:
        repo_path: Path to repository

    Returns:
        {
            "backend": ["Python 3.10", "FastAPI", "PostgreSQL"],
            "frontend": ["React", "TypeScript", "Tailwind CSS"],
            "package_managers": ["npm", "pip"],
            "infrastructure": ["Docker", "GitHub Actions"]
        }
    """
    detected = {
        "backend": [],
        "frontend": [],
        "package_managers": [],
        "infrastructure": [],
    }

    # Check for package.json (Node.js)
    if os.path.exists(os.path.join(repo_path, "package.json")):
        detected["package_managers"].append("npm/yarn")
        detected["frontend"].append("Node.js ecosystem")

    # Check for requirements.txt / poetry / pipenv (Python)
    if os.path.exists(os.path.join(repo_path, "requirements.txt")):
        detected["package_managers"].append("pip")
        detected["backend"].append("Python")

    if os.path.exists(os.path.join(repo_path, "pyproject.toml")):
        detected["package_managers"].append("poetry")
        detected["backend"].append("Python")

    # Check for go.mod (Go)
    if os.path.exists(os.path.join(repo_path, "go.mod")):
        detected["package_managers"].append("go")
        detected["backend"].append("Go")

    # Check for Cargo.toml (Rust)
    if os.path.exists(os.path.join(repo_path, "Cargo.toml")):
        detected["package_managers"].append("cargo")
        detected["backend"].append("Rust")

    # Check for Gemfile (Ruby)
    if os.path.exists(os.path.join(repo_path, "Gemfile")):
        detected["package_managers"].append("bundler")
        detected["backend"].append("Ruby")

    # Check for Dockerfile
    if os.path.exists(os.path.join(repo_path, "Dockerfile")):
        detected["infrastructure"].append("Docker")

    # Check for GitHub Actions
    if os.path.exists(os.path.join(repo_path, ".github/workflows")):
        detected["infrastructure"].append("GitHub Actions")

    # Check for tests
    test_paths = [
        os.path.join(repo_path, "tests"),
        os.path.join(repo_path, "test"),
        os.path.join(repo_path, "__tests__"),
    ]

    for test_path in test_paths:
        if os.path.exists(test_path):
            detected["infrastructure"].append("Automated Testing")
            break

    return detected


def generate_initial_tech_stack_doc(detected_stack: dict) -> str:
    """Generate initial TECH_STACK.md content."""
    doc = """# Tech Stack

This document describes the key technologies, libraries, and frameworks used in this project.

"""

    if detected_stack["backend"]:
        doc += "## Backend\n\n"
        for tech in detected_stack["backend"]:
            doc += f"- {tech}\n"
        doc += "\n"

    if detected_stack["frontend"]:
        doc += "## Frontend\n\n"
        for tech in detected_stack["frontend"]:
            doc += f"- {tech}\n"
        doc += "\n"

    if detected_stack["package_managers"]:
        doc += "## Package Managers\n\n"
        for pm in detected_stack["package_managers"]:
            doc += f"- {pm}\n"
        doc += "\n"

    if detected_stack["infrastructure"]:
        doc += "## Infrastructure & DevOps\n\n"
        for infra in detected_stack["infrastructure"]:
            doc += f"- {infra}\n"
        doc += "\n"

    doc += """## Adding New Dependencies

When adding dependencies to this project:

1. Update the appropriate package file (package.json, requirements.txt, etc.)
2. Document the purpose of the library in the relevant section above
3. Include a brief note on why this library was chosen
"""

    return doc


def generate_initial_decisions_doc() -> str:
    """Generate initial DECISIONS.md template."""
    return """# Decisions Log

This document tracks significant architectural decisions and changes made to the project.

Each entry documents the rationale behind major changes, helping team members understand the "why" behind code changes.

## Format

Each decision entry includes:
- **Date/PR**: When the decision was made
- **Title**: Brief description of the change
- **Summary**: 2-3 sentences explaining the rationale and impact
- **Alternatives Considered**: (Optional) Other options that were evaluated

---

## Adding Decisions

Decisions are automatically logged when PRs are merged. You can also manually add entries:

"""


def generate_initial_architecture_doc() -> str:
    """Generate initial ARCHITECTURE.md template."""
    return """# Architecture

## Overview

This document describes the high-level architecture of the project.

### Project Structure

- **src/**: Source code for the application
- **tests/**: Unit and integration tests
- **docs/**: Documentation
- **scripts/**: Utility scripts

## Key Components

Add your main modules and their responsibilities here.

## Data Flow

Describe how data flows through the system.

## Deployment

Add information about how the application is deployed.

## CI/CD Pipeline

Add information about the deployment pipeline.
"""


def bootstrap_repo(repo_path: str, anthropic_key: str = None, dry_run: bool = False, verbose: bool = False) -> dict:
    """
    Bootstrap documentation for a repository.

    Args:
        repo_path: Path to repository
        anthropic_key: Optional Anthropic API key for enhanced documentation
        dry_run: Don't write files
        verbose: Verbose logging

    Returns:
        Result dictionary
    """
    result = {
        "status": "pending",
        "repo_path": repo_path,
        "generated_files": [],
        "dry_run": dry_run,
    }

    try:
        if verbose:
            print(f"Bootstrapping documentation for {repo_path}...")

        # Detect stack
        if verbose:
            print("  → Detecting technology stack...")
        detected_stack = detect_technology_stack(repo_path)

        # Generate initial docs
        if verbose:
            print("  → Generating initial documentation...")

        tech_stack_doc = generate_initial_tech_stack_doc(detected_stack)
        decisions_doc = generate_initial_decisions_doc()
        architecture_doc = generate_initial_architecture_doc()

        # Initialize doc writer
        doc_writer = DocWriter(repo_path)
        
        if not dry_run:
            if verbose:
                print("  → Writing documentation files...")
            doc_writer.initialize_docs(
                tech_stack_content=tech_stack_doc,
                decisions_content=decisions_doc,
                architecture_content=architecture_doc,
            )

            result["generated_files"] = [
                "docs/wiki/TECH_STACK.md",
                "docs/wiki/DECISIONS.md",
                "docs/wiki/ARCHITECTURE.md",
            ]
        else:
            result["would_generate"] = [
                "docs/wiki/TECH_STACK.md",
                "docs/wiki/DECISIONS.md",
                "docs/wiki/ARCHITECTURE.md",
            ]

        result["detected_stack"] = detected_stack
        result["status"] = "completed"

        if verbose:
            print("✓ Bootstrap complete!")
            print(f"\nDetected Technologies:")
            print(f"  Backend: {', '.join(detected_stack['backend']) or 'None'}")
            print(f"  Frontend: {', '.join(detected_stack['frontend']) or 'None'}")
            print(f"  Infrastructure: {', '.join(detected_stack['infrastructure']) or 'None'}")

    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
        if verbose:
            import traceback
            print(f"Error: {e}")
            traceback.print_exc()

    return result


def main():
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Bootstrap documentation for an existing repository"
    )
    parser.add_argument("--repo", required=True, help="Path to repository root")
    parser.add_argument(
        "--anthropic-key",
        help="Anthropic API key (uses ANTHROPIC_API_KEY env var if not provided)"
    )
    parser.add_argument("--dry-run", action="store_true", help="Don't write files to disk")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose logging")

    args = parser.parse_args()
    anthropic_key = args.anthropic_key or os.getenv("ANTHROPIC_API_KEY")

    result = bootstrap_repo(
        repo_path=args.repo,
        anthropic_key=anthropic_key,
        dry_run=args.dry_run,
        verbose=args.verbose,
    )

    print(json.dumps(result, indent=2, default=str))
    sys.exit(0 if result["status"] == "completed" else 1)


if __name__ == "__main__":
    main()
