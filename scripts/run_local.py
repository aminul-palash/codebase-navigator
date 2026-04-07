#!/usr/bin/env python3
"""
Local CLI tool for testing the documentation generation pipeline.

Usage:
  python scripts/run_local.py --repo /path/to/repo --pr 42 --anthropic-key sk-...
"""

import argparse
import sys
import os
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from navigator.diff_analyzer import DiffAnalyzer
from navigator.noise_filter import NoiseFilter
from navigator.llm_engine import LLMEngine
from navigator.github_client import GitHubClient
from navigator.doc_writer import DocWriter


def run_pipeline(
    repo_path: str,
    pr_number: int = None,
    pr_diff: str = None,
    anthropic_key: str = None,
    github_token: str = None,
    github_repo: str = None,
    dry_run: bool = False,
    verbose: bool = False,
    output_json: bool = False,
) -> dict:
    """
    Run the documentation generation pipeline.

    Args:
        repo_path: Path to local repository
        pr_number: PR number (if integrating with GitHub)
        pr_diff: Raw diff to analyze (if not from GitHub)
        anthropic_key: Anthropic API key
        github_token: GitHub token (optional)
        github_repo: GitHub repo name "owner/repo" (optional)
        dry_run: If True, don't commit changes
        verbose: If True, print detailed logs
        output_json: If True, return JSON instead of human-readable output

    Returns:
        Result dictionary with status and generated content
    """
    result = {
        "status": "pending",
        "steps": [],
        "generated_content": {},
        "dry_run": dry_run,
    }

    try:
        # Step 1: Fetch PR info if using GitHub
        step1 = {"step": "fetch_pr", "status": "pending"}
        result["steps"].append(step1)

        if pr_diff is None and github_repo and github_token and pr_number:
            if verbose:
                print(f"[1/5] Fetching PR #{pr_number} from {github_repo}...")
            github_client = GitHubClient(github_token, github_repo)
            pr_info = github_client.fetch_pr(pr_number)
            pr_diff = pr_info["diff"]
            pr_title = pr_info["title"]
            pr_description = pr_info["body"]
            pr_labels = pr_info["labels"]
            step1["status"] = "completed"
            step1["pr_title"] = pr_title
        else:
            pr_title = "Local PR Analysis"
            pr_description = ""
            pr_labels = []
            step1["status"] = "skipped"

        result["steps"][-1] = step1

        # Step 2: Analyze diff
        step2 = {"step": "analyze_diff", "status": "pending"}
        result["steps"].append(step2)

        if verbose:
            print("[2/5] Analyzing diff...")

        analyzer = DiffAnalyzer()
        diff_analysis = analyzer.analyze(pr_diff)
        step2["status"] = "completed"
        step2["files_changed_count"] = len(diff_analysis["files_changed"])
        step2["dependencies_found"] = len(diff_analysis["dependencies_added"]) + len(
            diff_analysis["dependencies_removed"]
        )

        result["steps"][-1] = step2

        # Step 3: Filter noise
        step3 = {"step": "filter_noise", "status": "pending"}
        result["steps"].append(step3)

        if verbose:
            print("[3/5] Filtering noise...")

        filter = NoiseFilter()
        should_process, filter_reason = filter.should_process(
            pr_diff,
            changed_analysis=diff_analysis,
            pr_labels=pr_labels,
        )

        if not should_process:
            step3["status"] = "filtered"
            step3["filter_reason"] = filter_reason
            result["steps"][-1] = step3
            result["status"] = "filtered"
            if verbose:
                print(f"  → PR filtered: {filter_reason}")
            return result

        step3["status"] = "completed"
        step3["should_process"] = should_process

        result["steps"][-1] = step3

        # Step 4: Generate documentation
        step4 = {"step": "generate_docs", "status": "pending"}
        result["steps"].append(step4)

        if verbose:
            print("[4/5] Generating documentation...")

        if not anthropic_key:
            step4["status"] = "skipped"
            step4["reason"] = "No ANTHROPIC_API_KEY provided"
            result["steps"][-1] = step4
            result["status"] = "incomplete"
            if verbose:
                print("  → Skipped (no Anthropic API key)")
            return result

        llm = LLMEngine(anthropic_key)
        doc_writer = DocWriter(repo_path)

        # Get current docs as context
        current_tech_stack = doc_writer.read_file("TECH_STACK.md")
        current_decisions = doc_writer.read_file("DECISIONS.md")
        current_architecture = doc_writer.read_file("ARCHITECTURE.md")

        # Generate updates
        tech_stack_update = llm.suggest_tech_stack_update(
            current_tech_stack,
            pr_title,
            pr_description,
            diff_analysis,
            pr_number,
        )

        decisions_update = llm.suggest_decisions_entry(
            current_decisions,
            pr_title,
            pr_description,
            diff_analysis,
            pr_number,
        )

        architecture_update = llm.suggest_architecture_update(
            current_architecture,
            pr_title,
            pr_description,
            diff_analysis,
            pr_number,
        )

        step4["status"] = "completed"
        step4["tech_stack_update"] = tech_stack_update != "NO_UPDATE"
        step4["decisions_update"] = decisions_update != "NO_UPDATE"
        step4["architecture_update"] = architecture_update != "NO_UPDATE"

        result["steps"][-1] = step4

        # Step 5: Write docs
        step5 = {"step": "write_docs", "status": "pending"}
        result["steps"].append(step5)

        if verbose:
            print("[5/5] Writing documentation...")

        if not dry_run:
            updated_tech_stack = doc_writer.update_tech_stack(
                tech_stack_update, pr_number
            )
            updated_decisions = doc_writer.append_decision(
                decisions_update, pr_number, pr_title
            )
            updated_architecture = doc_writer.update_architecture(
                architecture_update, pr_number
            )

            doc_writer.write_file("TECH_STACK.md", updated_tech_stack)
            doc_writer.write_file("DECISIONS.md", updated_decisions)
            doc_writer.write_file("ARCHITECTURE.md", updated_architecture)

            step5["status"] = "completed"
            step5["files_written"] = [
                "docs/wiki/TECH_STACK.md",
                "docs/wiki/DECISIONS.md",
                "docs/wiki/ARCHITECTURE.md",
            ]
        else:
            step5["status"] = "completed"
            step5["dry_run"] = True
            step5["would_write"] = [
                "docs/wiki/TECH_STACK.md",
                "docs/wiki/DECISIONS.md",
                "docs/wiki/ARCHITECTURE.md",
            ]

        result["steps"][-1] = step5

        result["generated_content"] = {
            "tech_stack_update": tech_stack_update,
            "decisions_update": decisions_update,
            "architecture_update": architecture_update,
        }

        result["status"] = "completed"

    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
        if verbose:
            import traceback

            print(f"\nError: {e}")
            traceback.print_exc()

    return result


def main():
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Test codebase navigator documentation generation locally"
    )
    parser.add_argument("--repo", required=True, help="Path to repository root")
    parser.add_argument("--pr", type=int, help="PR number (requires --github-repo and --github-token)")
    parser.add_argument("--diff-file", help="Path to diff file to analyze")
    parser.add_argument("--anthropic-key", help="Anthropic API key (uses ANTHROPIC_API_KEY env var if not provided)")
    parser.add_argument(
        "--github-token",
        help="GitHub token for fetching PR (uses GITHUB_TOKEN env var if not provided)",
    )
    parser.add_argument("--github-repo", help="GitHub repo name: owner/repo")
    parser.add_argument("--dry-run", action="store_true", help="Don't write files to disk")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose logging")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()

    # Get API keys from env if not provided
    anthropic_key = args.anthropic_key or os.getenv("ANTHROPIC_API_KEY")
    github_token = args.github_token or os.getenv("GITHUB_TOKEN")

    # Load diff
    pr_diff = None
    if args.diff_file:
        with open(args.diff_file) as f:
            pr_diff = f.read()

    result = run_pipeline(
        repo_path=args.repo,
        pr_number=args.pr,
        pr_diff=pr_diff,
        anthropic_key=anthropic_key,
        github_token=github_token,
        github_repo=args.github_repo,
        dry_run=args.dry_run,
        verbose=args.verbose,
        output_json=args.json,
    )

    if args.json:
        print(json.dumps(result, indent=2, default=str))
    else:
        _print_result(result)

    sys.exit(0 if result["status"] == "completed" else 1)


def _print_result(result: dict) -> None:
    """Pretty-print result."""
    print(f"\nStatus: {result['status'].upper()}")

    if result["status"] == "error":
        print(f"Error: {result.get('error')}")
        return

    for step in result["steps"]:
        icon = (
            "✓"
            if step["status"] == "completed"
            else "✗"
            if step["status"] == "error"
            else "⊘"
            if step["status"] == "filtered"
            else "→"
        )
        print(f"{icon} {step['step']}: {step['status']}")

        if step["status"] == "filtered":
            print(f"  Reason: {step.get('filter_reason')}")

    print("\nGenerated Content:")
    for key, content in result["generated_content"].items():
        if content and content != "NO_UPDATE":
            print(f"\n{key}:")
            print("  " + content[:100].replace("\n", "\n  ") + "...")


if __name__ == "__main__":
    main()
