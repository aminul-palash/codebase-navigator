"""
Doc Writer — Handles updating markdown documentation files.

Merges LLM-generated content into existing documentation files.
"""

from typing import Optional
from datetime import datetime
import os


class DocWriter:
    """Manages documentation file updates."""

    def __init__(self, repo_path: str = ".", docs_path: str = "docs/wiki"):
        """
        Initialize doc writer.

        Args:
            repo_path: Root path of the repository
            docs_path: Path where documentation files are stored (relative to repo_path)
        """
        self.repo_path = repo_path
        self.docs_path = docs_path
        self.full_docs_path = os.path.join(repo_path, docs_path)

    def _ensure_docs_dir(self) -> None:
        """Ensure docs directory exists."""
        os.makedirs(self.full_docs_path, exist_ok=True)

    def get_file_path(self, filename: str) -> str:
        """Get full path to a doc file."""
        return os.path.join(self.full_docs_path, filename)

    def read_file(self, filename: str) -> str:
        """
        Read existing markdown file.

        Args:
            filename: File to read (e.g., "TECH_STACK.md")

        Returns:
            File content, or empty string if file doesn't exist
        """
        filepath = self.get_file_path(filename)
        if not os.path.exists(filepath):
            return ""
        with open(filepath, "r") as f:
            return f.read()

    def write_file(self, filename: str, content: str) -> None:
        """
        Write markdown file.

        Args:
            filename: File to write (e.g., "TECH_STACK.md")
            content: File content
        """
        self._ensure_docs_dir()
        filepath = self.get_file_path(filename)
        with open(filepath, "w") as f:
            f.write(content)

    def update_tech_stack(self, llm_suggestion: str, pr_number: int) -> str:
        """
        Update TECH_STACK.md with new dependencies.

        Args:
            llm_suggestion: Content from LLMEngine.suggest_tech_stack_update()
            pr_number: PR number for context

        Returns:
            Updated file content
        """
        if llm_suggestion.strip() == "NO_UPDATE":
            return self.read_file("TECH_STACK.md")

        current = self.read_file("TECH_STACK.md")

        # If file is empty, create header
        if not current.strip():
            current = "# Tech Stack\n\n"

        # Append new content
        updated = current.rstrip() + "\n\n" + llm_suggestion.strip() + "\n"

        return updated

    def append_decision(self, llm_suggestion: str, pr_number: int, pr_title: str) -> str:
        """
        Append entry to DECISIONS.md.

        Args:
            llm_suggestion: Content from LLMEngine.suggest_decisions_entry()
            pr_number: PR number
            pr_title: PR title

        Returns:
            Updated file content
        """
        if llm_suggestion.strip() == "NO_UPDATE":
            return self.read_file("DECISIONS.md")

        current = self.read_file("DECISIONS.md")

        # If file is empty, create header
        if not current.strip():
            current = "# Decisions Log\n\n"

        # Append new entry
        updated = current.rstrip() + "\n\n" + llm_suggestion.strip() + "\n"

        return updated

    def update_architecture(self, llm_suggestion: str, pr_number: int) -> str:
        """
        Update ARCHITECTURE.md with structural changes.

        Args:
            llm_suggestion: Content from LLMEngine.suggest_architecture_update()
            pr_number: PR number

        Returns:
            Updated file content
        """
        if llm_suggestion.strip() == "NO_UPDATE":
            return self.read_file("ARCHITECTURE.md")

        current = self.read_file("ARCHITECTURE.md")

        # If file is empty, create header
        if not current.strip():
            current = "# Architecture\n\n"

        # TODO: More sophisticated merging logic for ARCHITECTURE.md
        # For now, just append with a note
        updated = current.rstrip() + "\n\n" + llm_suggestion.strip() + "\n"

        return updated

    def initialize_docs(
        self, 
        tech_stack_content: Optional[str] = None,
        decisions_content: Optional[str] = None,
        architecture_content: Optional[str] = None,
    ) -> None:
        """
        Initialize documentation files in the repository.

        Used by bootstrap.py to create initial docs structure.

        Args:
            tech_stack_content: Initial TECH_STACK.md content
            decisions_content: Initial DECISIONS.md content
            architecture_content: Initial ARCHITECTURE.md content
        """
        self._ensure_docs_dir()

        if tech_stack_content:
            self.write_file("TECH_STACK.md", tech_stack_content)

        if decisions_content:
            self.write_file("DECISIONS.md", decisions_content)

        if architecture_content:
            self.write_file("ARCHITECTURE.md", architecture_content)

    def create_feature_wiki(self, feature_name: str, content: str) -> None:
        """
        Create a feature-specific wiki page.

        Args:
            feature_name: Feature name (e.g., "Payments", "Authentication")
            content: Wiki page content
        """
        self._ensure_docs_dir()
        filename = f"{feature_name}.md"
        self.write_file(filename, content)

    # Helper methods for building standard doc sections

    @staticmethod
    def format_tech_stack_entry(
        name: str, version: str, description: str, pr_number: int
    ) -> str:
        """
        Format a single tech stack entry.

        Returns markdown line for a dependency.
        """
        return f"- **{name}** ({version}) - {description} - Added in PR #{pr_number}"

    @staticmethod
    def format_decision_entry(
        pr_number: int, pr_title: str, summary: str, date: Optional[str] = None
    ) -> str:
        """
        Format a decision log entry.

        Returns markdown section for a decision.
        """
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")

        return f"""## {date} | PR #{pr_number}
**Title**: {pr_title}
**Summary**: {summary}
"""

    @staticmethod
    def format_architecture_section(
        module_name: str, description: str, components: Optional[list] = None
    ) -> str:
        """
        Format an architecture section for a module.

        Returns markdown section for a module.
        """
        content = f"## {module_name}\n\n{description}\n"

        if components:
            content += "\n### Components\n"
            for component in components:
                content += f"- {component}\n"

        return content
