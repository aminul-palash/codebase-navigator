"""
Parse git diffs and extract meaningful changes for documentation purposes.

Filters out noise and identifies:
  - Changed files and their types
  - Dependencies added/removed
  - New modules/folders
  - Key structural changes
"""

import re
from typing import Dict, List, Set, Tuple, Any


class DiffAnalyzer:
    """Analyzes unified git diffs and extracts structured change information."""

    # Common dependency file patterns
    DEPENDENCY_FILES = {
        "package.json": "npm",
        "requirements.txt": "pip",
        "Poetry.lock": "poetry",
        "Pipfile": "pipenv",
        "go.mod": "go",
        "Gemfile": "bundler",
        "pom.xml": "maven",
        "build.gradle": "gradle",
        "Cargo.toml": "cargo",
        "composer.json": "composer",
    }

    # Structural files that indicate architectural changes
    STRUCTURAL_FILES = {
        "src/",
        "app/",
        "core/",
        "api/",
        "models/",
        "config/",
        "middleware/",
        "routes/",
        "controllers/",
        "services/",
    }

    # Lock files that don't need processing
    LOCK_FILES = {
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "Pipfile.lock",
        "Poetry.lock",
        "go.sum",
        "Gemfile.lock",
        "composer.lock",
        "Cargo.lock",
    }

    def __init__(self):
        """Initialize the diff analyzer."""
        self.changes = {
            "files_changed": [],
            "files_added": [],
            "files_deleted": [],
            "dependencies_added": [],
            "dependencies_removed": [],
            "new_modules": set(),
            "modified_modules": set(),
            "total_meaningful_lines": 0,
            "has_structural_changes": False,
            "raw_diff_summary": "",
        }

    def analyze(self, diff: str) -> Dict[str, Any]:
        """
        Parse a unified git diff and extract changes.

        Args:
            diff: Raw unified diff string

        Returns:
            Dict with structure:
            {
                "files_changed": [list of changed files],
                "files_added": [list of new files],
                "files_deleted": [list of deleted files],
                "dependencies_added": [
                    {"file": "requirements.txt", "manager": "pip", "libs": ["pandas==1.0", ...]},
                    ...
                ],
                "dependencies_removed": [...same structure...],
                "new_modules": [list of new top-level folders/"modules"],
                "modified_modules": [list of modified structural folders],
                "total_meaningful_lines": int,
                "has_structural_changes": bool,
                "raw_diff_summary": "brief human-readable summary"
            }
        """
        self.changes = {
            "files_changed": [],
            "files_added": [],
            "files_deleted": [],
            "dependencies_added": [],
            "dependencies_removed": [],
            "new_modules": set(),
            "modified_modules": set(),
            "total_meaningful_lines": 0,
            "has_structural_changes": False,
            "raw_diff_summary": "",
        }

        if not diff or not diff.strip():
            return self.changes

        parsed_files = self._parse_diff(diff)
        for file_info in parsed_files:
            self._process_file(file_info)

        # Convert sets to lists for JSON serialization
        self.changes["new_modules"] = sorted(list(self.changes["new_modules"]))
        self.changes["modified_modules"] = sorted(list(self.changes["modified_modules"]))
        self.changes["raw_diff_summary"] = self._generate_summary()

        return self.changes

    def _parse_diff(self, diff: str) -> List[Dict[str, Any]]:
        """
        Parse unified diff into a list of file change objects.

        Returns:
            [
                {
                    "path": "file/path.txt",
                    "status": "added|modified|deleted",
                    "additions": [list of added lines],
                    "deletions": [list of deleted lines],
                    "raw_hunks": [hunks with context]
                },
                ...
            ]
        """
        files = []
        current_file = None
        hunk_pattern = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")

        lines = diff.split("\n")
        i = 0
        while i < len(lines):
            line = lines[i]

            # File header: diff --git a/path b/path
            if line.startswith("diff --git"):
                if current_file:
                    files.append(current_file)
                match = re.search(r"diff --git a/(.*) b/(.*)", line)
                if match:
                    path = match.group(2)
                    current_file = {
                        "path": path,
                        "status": "modified",
                        "additions": [],
                        "deletions": [],
                        "raw_hunks": [],
                    }

            # New file
            elif line.startswith("new file mode"):
                if current_file:
                    current_file["status"] = "added"

            # Deleted file
            elif line.startswith("deleted file mode"):
                if current_file:
                    current_file["status"] = "deleted"

            # Hunk header
            elif hunk_pattern.match(line) and current_file:
                current_file["raw_hunks"].append(line)
                i += 1
                # Collect hunk lines
                while i < len(lines):
                    hunk_line = lines[i]
                    # Stop if we hit another hunk or file diff
                    if hunk_line.startswith("@@") or hunk_line.startswith("diff --git"):
                        i -= 1
                        break
                    # Stop if we hit a line that's not part of the hunk
                    if not (hunk_line.startswith("+") or hunk_line.startswith("-") or hunk_line.startswith(" ")):
                        if hunk_line.strip():  # Not empty line
                            i -= 1
                            break
                    if hunk_line.startswith("+") and not hunk_line.startswith("+++"):
                        current_file["additions"].append(hunk_line[1:])
                    elif hunk_line.startswith("-") and not hunk_line.startswith("---"):
                        current_file["deletions"].append(hunk_line[1:])
                    i += 1

            i += 1

        if current_file:
            files.append(current_file)

        return files

    def _process_file(self, file_info: Dict[str, Any]) -> None:
        """Process a single file change and update self.changes."""
        path = file_info["path"]
        status = file_info["status"]

        # Track file changes
        if status == "added":
            self.changes["files_added"].append(path)
        elif status == "deleted":
            self.changes["files_deleted"].append(path)
        else:
            self.changes["files_changed"].append(path)

        # Skip lock files and auto-generated files
        if self._should_ignore_file(path):
            return

        # Count meaningful lines
        meaningful_adds = [l for l in file_info["additions"] if l.strip()]
        meaningful_dels = [l for l in file_info["deletions"] if l.strip()]
        self.changes["total_meaningful_lines"] += len(meaningful_adds) + len(meaningful_dels)

        # Check for dependency changes
        self._extract_dependencies(path, file_info)

        # Check for new modules
        self._extract_modules(path, status)

        # Check for structural changes
        self._check_structural_changes(path)

    def _should_ignore_file(self, path: str) -> bool:
        """Check if file should be ignored in analysis."""
        # Skip lock files
        if path.split("/")[-1] in self.LOCK_FILES:
            return True
        # Skip common auto-generated files
        if path.endswith((".min.js", ".min.css", ".pyc", ".o", ".so")):
            return True
        # Skip hidden files
        if "/.git" in path or "/.github" in path or "/__pycache__" in path:
            return True
        return False

    def _extract_dependencies(self, path: str, file_info: Dict[str, Any]) -> None:
        """Extract added/removed dependencies from dependency files."""
        filename = path.split("/")[-1]
        if filename not in self.DEPENDENCY_FILES:
            return

        manager = self.DEPENDENCY_FILES[filename]

        # For each dependency file type, extract new dependencies
        if filename == "package.json":
            self._extract_npm_deps(file_info, path, manager)
        elif filename == "requirements.txt":
            self._extract_pip_deps(file_info, path, manager)
        else:
            # Generic fallback for other dep files
            self._extract_generic_deps(file_info, path, manager)

    def _extract_npm_deps(
        self, file_info: Dict[str, Any], path: str, manager: str
    ) -> None:
        """Extract npm dependencies from package.json additions/deletions."""
        added_libs = []
        removed_libs = []

        for line in file_info["additions"]:
            # Match lines like:  "lodash": "^4.0.0", or "express": "^5.0.0"
            match = re.search(r'"([^"]+)":\s*"([^"]+)"', line)
            if match:
                name, version = match.groups()
                # Skip workspace/private packages and common keys
                if not name.startswith("_") and name not in ("name", "version", "description"):
                    added_libs.append(f"{name}@{version}")

        for line in file_info["deletions"]:
            match = re.search(r'"([^"]+)":\s*"([^"]+)"', line)
            if match:
                name, version = match.groups()
                if not name.startswith("_") and name not in ("name", "version", "description"):
                    removed_libs.append(f"{name}@{version}")

        if added_libs:
            self.changes["dependencies_added"].append(
                {"file": path, "manager": manager, "libs": added_libs}
            )
        if removed_libs:
            self.changes["dependencies_removed"].append(
                {"file": path, "manager": manager, "libs": removed_libs}
            )

    def _extract_pip_deps(self, file_info: Dict[str, Any], path: str, manager: str) -> None:
        """Extract pip dependencies from requirements.txt additions/deletions."""
        added_libs = []
        removed_libs = []

        for line in file_info["additions"]:
            line = line.strip()
            if line and not line.startswith("#"):
                # Handle common pip formats: package==1.0, package>=1.0, package[extra]==1.0
                match = re.match(r"^([a-zA-Z0-9\-_.]+)(?:\[.*?\])?(.*)", line)
                if match:
                    added_libs.append(line)

        for line in file_info["deletions"]:
            line = line.strip()
            if line and not line.startswith("#"):
                match = re.match(r"^([a-zA-Z0-9\-_.]+)(?:\[.*?\])?(.*)", line)
                if match:
                    removed_libs.append(line)

        if added_libs:
            self.changes["dependencies_added"].append(
                {"file": path, "manager": manager, "libs": added_libs}
            )
        if removed_libs:
            self.changes["dependencies_removed"].append(
                {"file": path, "manager": manager, "libs": removed_libs}
            )

    def _extract_generic_deps(
        self, file_info: Dict[str, Any], path: str, manager: str
    ) -> None:
        """Generic dependency extraction for other formats."""
        # This is a placeholder for other dependency file types
        # Can be extended based on specific needs
        pass

    def _extract_modules(self, path: str, status: str) -> None:
        """Extract new/modified top-level modules from file path."""
        parts = path.split("/")
        if len(parts) < 2:
            return

        top_level = parts[0]

        # Check if it's a code directory (not config/doc)
        if top_level in ("src", "app", "lib", "core", "api", "services"):
            if status == "added":
                self.changes["new_modules"].add(top_level)
            else:
                self.changes["modified_modules"].add(top_level)

    def _check_structural_changes(self, path: str) -> None:
        """Check if this file represents a structural change."""
        for structural_prefix in self.STRUCTURAL_FILES:
            if path.startswith(structural_prefix):
                self.changes["has_structural_changes"] = True
                return

    def _generate_summary(self) -> str:
        """Generate a brief human-readable summary of changes."""
        parts = []

        if self.changes["files_added"]:
            parts.append(f"{len(self.changes['files_added'])} files added")
        if self.changes["files_deleted"]:
            parts.append(f"{len(self.changes['files_deleted'])} files deleted")
        if self.changes["files_changed"]:
            parts.append(f"{len(self.changes['files_changed'])} files modified")

        if self.changes["dependencies_added"]:
            total_deps = sum(len(d["libs"]) for d in self.changes["dependencies_added"])
            parts.append(f"{total_deps} dependencies added")

        if self.changes["dependencies_removed"]:
            total_deps = sum(len(d["libs"]) for d in self.changes["dependencies_removed"])
            parts.append(f"{total_deps} dependencies removed")

        return "; ".join(parts) if parts else "No meaningful changes"
