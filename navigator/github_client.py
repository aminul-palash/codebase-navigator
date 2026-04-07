"""
GitHub Client — Interface to GitHub API for PR data and doc commits.

Fetches PR information and commits updated documentation back to the repository.
"""

from typing import Dict, Any, Optional
from github import Github
from github.GithubException import GithubException
import base64


class GitHubClient:
    """Interacts with GitHub API for PR data and file commits."""

    def __init__(self, token: str, repo_name: str):
        """
        Initialize GitHub client.

        Args:
            token: GitHub personal access token (e.g., ghp_...)
            repo_name: Repository in format "owner/repo"
        """
        self.github = Github(token)
        self.repo = self.github.get_repo(repo_name)
        self.repo_name = repo_name

    def fetch_pr(self, pr_number: int) -> Dict[str, Any]:
        """
        Fetch PR information including diff.

        Args:
            pr_number: Pull request number

        Returns:
            {
                "number": 42,
                "title": "Add Stripe support",
                "body": "Description...",
                "labels": ["feature", "payment"],
                "diff": "diff --git a/...",
                "files_changed": ["package.json", "src/payments.py"],
                "merged": True,
                "merge_commit_sha": "abc123..."
            }
        """
        try:
            pr = self.repo.get_pull(pr_number)

            # Get diff as raw patch
            diff = pr.patch

            # Extract file names from the diff manually since PyGithub doesn't directly expose this
            files_changed = [f.filename for f in pr.get_files()]

            # Check if PR is merged
            merged = pr.merged
            merge_commit_sha = pr.merge_commit_sha if merged else None

            # Get labels
            labels = [label.name for label in pr.labels]

            return {
                "number": pr_number,
                "title": pr.title,
                "body": pr.body or "",
                "labels": labels,
                "diff": diff,
                "files_changed": files_changed,
                "merged": merged,
                "merge_commit_sha": merge_commit_sha,
                "created_at": pr.created_at,
                "merged_at": pr.merged_at,
            }
        except GithubException as e:
            raise RuntimeError(f"Failed to fetch PR #{pr_number}: {e}")

    def commit_files(
        self,
        files: Dict[str, str],
        message: str,
        branch: str = "main",
        create_branch: bool = False,
    ) -> Dict[str, Any]:
        """
        Commit updated files to repository.

        Args:
            files: Dict of {filepath: content}
            message: Commit message
            branch: Target branch (default: main)
            create_branch: If True, create a new branch for the commit

        Returns:
            {
                "commit_sha": "abc123...",
                "committed_files": ["docs/wiki/TECH_STACK.md"],
                "message": "...",
                "branch": "main"
            }
        """
        try:
            # Get current branch reference
            try:
                ref = self.repo.get_git_ref(f"heads/{branch}")
                latest_commit = self.repo.get_git_commit(ref.object.sha)
            except GithubException:
                raise RuntimeError(f"Branch '{branch}' not found in repository")

            # Create a tree with updated files
            tree_data = []
            for filepath, content in files.items():
                tree_data.append(
                    self.repo.get_git_tree(latest_commit.tree.sha).element(
                        path=filepath,
                        mode="100644",
                        type="blob",
                        content=content,
                    )
                )

            # Create new tree
            new_tree = self.repo.create_git_tree(tree_data, base_tree=latest_commit.tree)

            # Create new commit
            new_commit = self.repo.create_git_commit(message, new_tree, [latest_commit])

            # Update branch reference
            ref.edit(sha=new_commit.sha)

            return {
                "commit_sha": new_commit.sha,
                "committed_files": list(files.keys()),
                "message": message,
                "branch": branch,
            }
        except GithubException as e:
            raise RuntimeError(f"Failed to commit files: {e}")

    def create_or_update_file(
        self, filepath: str, content: str, message: str, branch: str = "main"
    ) -> Dict[str, Any]:
        """
        Create or update a single file (simpler API for single files).

        Args:
            filepath: Path to file (relative to repo root)
            content: File content
            message: Commit message
            branch: Target branch

        Returns:
            Commit information
        """
        return self.commit_files({filepath: content}, message, branch)

    def get_file_content(self, filepath: str, branch: str = "main") -> Optional[str]:
        """
        Fetch file content from repository.

        Args:
            filepath: Path to file
            branch: Branch to fetch from

        Returns:
            File content or None if file doesn't exist
        """
        try:
            file = self.repo.get_contents(filepath, ref=branch)
            if isinstance(file, list):
                # Shouldn't happen for single file path, but handle it
                return None
            return file.decoded_content.decode("utf-8")
        except GithubException:
            return None

    def file_exists(self, filepath: str, branch: str = "main") -> bool:
        """Check if file exists in repository."""
        return self.get_file_content(filepath, branch) is not None

    def get_repo_info(self) -> Dict[str, Any]:
        """Fetch basic repository information."""
        return {
            "name": self.repo.name,
            "full_name": self.repo.full_name,
            "description": self.repo.description,
            "language": self.repo.language,
            "default_branch": self.repo.default_branch,
            "created_at": self.repo.created_at,
            "updated_at": self.repo.updated_at,
        }
