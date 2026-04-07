"""
Noise filter to determine if a PR diff is worth processing for documentation.

Filters out:
  - Lock file-only changes
  - Whitespace-only changes
  - Very small diffs (< minimum lines)
  - Skip-docs labeled PRs (requires GitHub context)
"""

from typing import Dict, Any, List
import re


class NoiseFilter:
    """Filters trivial or non-meaningful diffs from documentation processing."""

    # Files to completely ignore
    IGNORED_FILES = {
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "Pipfile.lock",
        "Poetry.lock",
        "go.sum",
        "Gemfile.lock",
        "composer.lock",
        "Cargo.lock",
        ".lock",
        ".DS_Store",
    }

    # Patterns for non-meaningful changes
    IGNORED_PATTERNS = {
        r"^\s*//",  # comments
        r"^\s*#",  # comments
        r"^\s*$",  # empty lines
        r"^\s*\{?\s*\"?\s*$",  # only brackets/braces
        r"^\s*\}\s*$",  # closing braces
    }

    def __init__(self, min_diff_lines: int = 10, skip_labels: List[str] = None):
        """
        Initialize the noise filter.

        Args:
            min_diff_lines: Minimum number of meaningful lines to process PR
            skip_labels: List of GitHub labels that disable processing (e.g., "chore", "skip-docs")
        """
        self.min_diff_lines = min_diff_lines
        self.skip_labels = skip_labels or ["skip-docs"]

    def should_process(
        self,
        diff: str,
        changed_analysis: Dict[str, Any] = None,
        pr_labels: List[str] = None,
    ) -> tuple[bool, str]:
        """
        Determine if a PR should be processed for documentation updates.

        Args:
            diff: Raw unified diff string
            changed_analysis: Result from DiffAnalyzer.analyze() (optional, can be computed here)
            pr_labels: List of PR labels from GitHub (e.g., ["bug", "chore", "documentation"])

        Returns:
            (should_process: bool, reason: str)
            reason explains why it was skipped if should_process is False
        """
        # Check skip labels first (cheap check)
        if pr_labels:
            skip_label = self._check_skip_labels(pr_labels)
            if skip_label:
                return False, f"PR labeled with skip label: {skip_label}"

        # Check if only lock files changed
        if self._is_lock_file_only(diff):
            return True, ""  # Lock files don't prevent processing, but don't trigger it

        # Analyze diff structure
        if not changed_analysis:
            from navigator.diff_analyzer import DiffAnalyzer

            analyzer = DiffAnalyzer()
            changed_analysis = analyzer.analyze(diff)

        # Check if diff contains meaningful changes
        if changed_analysis["total_meaningful_lines"] < self.min_diff_lines:
            return (
                False,
                f"Diff too small: {changed_analysis['total_meaningful_lines']} meaningful lines"
                f" (min: {self.min_diff_lines})",
            )

        # Check if all changes are formatting-only
        if self._is_formatting_only(diff):
            return False, "Diff contains only formatting/whitespace changes"

        # If we got here, it's worth processing
        return True, ""

    def _check_skip_labels(self, pr_labels: List[str]) -> str or None:
        """
        Check if PR has any of the skip labels.

        Returns:
            The matching skip label if found, None otherwise
        """
        for label in pr_labels:
            if label.lower() in [s.lower() for s in self.skip_labels]:
                return label
        return None

    def _is_lock_file_only(self, diff: str) -> bool:
        """
        Check if diff only touches lock files.

        Returns:
            True if all changed files are lock files
        """
        # Extract all file names from diff
        file_pattern = re.compile(r"^diff --git a/.* b/(.+)$", re.MULTILINE)
        files = file_pattern.findall(diff)

        if not files:
            return False

        # Check if all files are in ignored list
        for file in files:
            filename = file.split("/")[-1]
            # Check exact matches and pattern matches
            if filename not in self.IGNORED_FILES and not any(
                pattern in filename for pattern in [".lock", ".lockfile"]
            ):
                return False

        return True

    def _is_formatting_only(self, diff: str) -> bool:
        """
        Check if diff contains only formatting/whitespace changes.

        Returns:
            True if all changes are whitespace or code formatting
        """
        lines = diff.split("\n")
        meaningful_changes = 0

        for line in lines:
            # Skip non-change lines
            if not line.startswith("+") and not line.startswith("-"):
                continue
            if line.startswith("+++") or line.startswith("---"):
                continue

            # Remove the +/- prefix
            content = line[1:].strip()

            # Check if this is a meaningful change
            if not content:  # Empty after stripping
                continue

            # Check against ignored patterns
            if any(re.match(pattern, content) for pattern in self.IGNORED_PATTERNS):
                continue

            # Check if it's only whitespace changes (e.g., indentation)
            original_line = line[1:]
            if original_line.strip() == content:
                meaningful_changes += 1

        return meaningful_changes == 0

    def get_noise_report(self, diff: str, changed_analysis: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Generate a detailed report on why a diff might be filtered.

        Returns:
            {
                "is_lock_file_only": bool,
                "is_formatting_only": bool,
                "meaningful_lines": int,
                "meets_minimum": bool,
                "reasons_to_skip": [list of reasons]
            }
        """
        if not changed_analysis:
            from navigator.diff_analyzer import DiffAnalyzer

            analyzer = DiffAnalyzer()
            changed_analysis = analyzer.analyze(diff)

        report = {
            "is_lock_file_only": self._is_lock_file_only(diff),
            "is_formatting_only": self._is_formatting_only(diff),
            "meaningful_lines": changed_analysis["total_meaningful_lines"],
            "meets_minimum": changed_analysis["total_meaningful_lines"] >= self.min_diff_lines,
            "reasons_to_skip": [],
        }

        if report["is_lock_file_only"]:
            report["reasons_to_skip"].append("Only lock files changed")
        if report["is_formatting_only"]:
            report["reasons_to_skip"].append("Only formatting changes")
        if not report["meets_minimum"]:
            report["reasons_to_skip"].append(
                f"Too few meaningful changes ({report['meaningful_lines']} < {self.min_diff_lines})"
            )

        return report
