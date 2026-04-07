"""
Integration tests for LLM, GitHub, and Doc Writer modules.

These tests require ANTHROPIC_API_KEY environment variable to be set.
"""

import pytest
import os
import tempfile
from unittest.mock import Mock, patch, MagicMock
from navigator.llm_engine import LLMEngine
from navigator.github_client import GitHubClient
from navigator.doc_writer import DocWriter


class TestLLMEngine:
    """Tests for LLMEngine."""

    @pytest.fixture
    def engine(self):
        """Create LLMEngine instance."""
        api_key = os.getenv("ANTHROPIC_API_KEY", "test-key")
        return LLMEngine(api_key, model="claude-sonnet-4-20250514", max_tokens=500)

    def test_llm_engine_initialization(self, engine):
        """Test LLM engine can be initialized."""
        assert engine.model == "claude-sonnet-4-20250514"
        assert engine.max_tokens == 500

    @patch("navigator.llm_engine.Anthropic")
    def test_suggest_tech_stack_update(self, mock_anthropic, engine):
        """Test tech stack suggestion generation."""
        # Mock the API response
        mock_client = Mock()
        mock_message = Mock()
        mock_message.content = [Mock(text="- **React** (18.2.0) - UI library")]
        mock_client.messages.create.return_value = mock_message
        
        engine.client = mock_client

        diff_analysis = {
            "dependencies_added": [{"manager": "npm", "libs": ["react@18.2.0"]}],
            "dependencies_removed": [],
            "raw_diff_summary": "Added React dependency",
        }

        result = engine.suggest_tech_stack_update(
            current_content="# Tech Stack\n",
            pr_title="Add React UI",
            pr_description="Adding React for UI",
            diff_analysis=diff_analysis,
            pr_number=42,
        )

        assert isinstance(result, str)
        assert len(result) > 0

    @patch("navigator.llm_engine.Anthropic")
    def test_suggest_decisions_entry(self, mock_anthropic, engine):
        """Test decisions entry generation."""
        mock_client = Mock()
        mock_message = Mock()
        mock_message.content = [
            Mock(text="## PR #42\n**Title**: Add React UI\n**Summary**: Chose React for better component model.")
        ]
        mock_client.messages.create.return_value = mock_message
        
        engine.client = mock_client

        diff_analysis = {
            "files_changed": ["package.json", "src/App.jsx"],
            "raw_diff_summary": "Added React files",
        }

        result = engine.suggest_decisions_entry(
            current_content="# Decisions Log\n",
            pr_title="Add React UI",
            pr_description="",
            diff_analysis=diff_analysis,
            pr_number=42,
        )

        assert isinstance(result, str)
        assert "PR #42" in result or "React" in result

    @patch("navigator.llm_engine.Anthropic")
    def test_suggest_architecture_update(self, mock_anthropic, engine):
        """Test architecture update generation."""
        mock_client = Mock()
        mock_message = Mock()
        mock_message.content = [Mock(text="## Frontend\n\nAdded React component layer")]
        mock_client.messages.create.return_value = mock_message
        
        engine.client = mock_client

        diff_analysis = {
            "new_modules": ["src/components"],
            "modified_modules": [],
            "raw_diff_summary": "Added components directory",
        }

        result = engine.suggest_architecture_update(
            current_content="# Architecture\n",
            pr_title="Add React UI",
            pr_description="",
            diff_analysis=diff_analysis,
            pr_number=42,
        )

        assert isinstance(result, str)


class TestDocWriter:
    """Tests for DocWriter."""

    @pytest.fixture
    def temp_repo(self):
        """Create temporary repo directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    def test_doc_writer_initialization(self, temp_repo):
        """Test DocWriter initialization."""
        writer = DocWriter(temp_repo)
        assert writer.repo_path == temp_repo
        assert writer.docs_path == "docs/wiki"

    def test_create_docs_directory(self, temp_repo):
        """Test that docs directory is created."""
        writer = DocWriter(temp_repo)
        writer._ensure_docs_dir()
        
        docs_path = os.path.join(temp_repo, "docs/wiki")
        assert os.path.exists(docs_path)

    def test_write_and_read_file(self, temp_repo):
        """Test writing and reading files."""
        writer = DocWriter(temp_repo)
        
        content = "# Tech Stack\n\n- Python 3.10\n"
        writer.write_file("TECH_STACK.md", content)
        
        read_content = writer.read_file("TECH_STACK.md")
        assert read_content == content

    def test_read_nonexistent_file(self, temp_repo):
        """Test reading nonexistent file returns empty string."""
        writer = DocWriter(temp_repo)
        content = writer.read_file("NONEXISTENT.md")
        assert content == ""

    def test_update_tech_stack(self, temp_repo):
        """Test updating tech stack file."""
        writer = DocWriter(temp_repo)
        
        # Initialize with some content
        initial = "# Tech Stack\n\n- Python 3.10\n"
        writer.write_file("TECH_STACK.md", initial)
        
        # Update with new content
        update = "- FastAPI (0.104.1) - Web framework"
        updated = writer.update_tech_stack(update, pr_number=42)
        
        assert "Python 3.10" in updated
        assert "FastAPI" in updated

    def test_update_tech_stack_no_update(self, temp_repo):
        """Test NO_UPDATE response is handled."""
        writer = DocWriter(temp_repo)
        
        initial = "# Tech Stack\n"
        writer.write_file("TECH_STACK.md", initial)
        
        updated = writer.update_tech_stack("NO_UPDATE", pr_number=42)
        assert updated == initial

    def test_append_decision(self, temp_repo):
        """Test appending to decisions file."""
        writer = DocWriter(temp_repo)
        
        initial = "# Decisions Log\n\n"
        writer.write_file("DECISIONS.md", initial)
        
        decision = "## PR #42\n**Title**: Add FastAPI\n**Summary**: Chose FastAPI for performance."
        updated = writer.append_decision(decision, pr_number=42, pr_title="Add FastAPI")
        
        assert "Decisions Log" in updated
        assert "FastAPI" in updated

    def test_initialize_docs(self, temp_repo):
        """Test initializing all docs at once."""
        writer = DocWriter(temp_repo)
        
        writer.initialize_docs(
            tech_stack_content="# Tech Stack\n- Python",
            decisions_content="# Decisions\n",
            architecture_content="# Architecture\n",
        )
        
        assert os.path.exists(os.path.join(temp_repo, "docs/wiki/TECH_STACK.md"))
        assert os.path.exists(os.path.join(temp_repo, "docs/wiki/DECISIONS.md"))
        assert os.path.exists(os.path.join(temp_repo, "docs/wiki/ARCHITECTURE.md"))

    def test_format_tech_stack_entry(self):
        """Test formatting tech stack entries."""
        entry = DocWriter.format_tech_stack_entry("React", "18.2.0", "UI library", 42)
        assert "React" in entry
        assert "18.2.0" in entry
        assert "PR #42" in entry

    def test_format_decision_entry(self):
        """Test formatting decision entries."""
        entry = DocWriter.format_decision_entry(42, "Add React", "Chose React for components")
        assert "PR #42" in entry
        assert "React" in entry
        assert "components" in entry


class TestGitHubClientMocked:
    """Tests for GitHubClient (mocked to avoid real API calls)."""

    @patch("navigator.github_client.Github")
    def test_github_client_initialization(self, mock_github):
        """Test GitHubClient initialization."""
        mock_repo = Mock()
        mock_github.return_value.get_repo.return_value = mock_repo
        
        client = GitHubClient("test-token", "owner/repo")
        
        assert client.repo_name == "owner/repo"
        mock_github.assert_called_once_with("test-token")

    @patch("navigator.github_client.Github")
    def test_fetch_pr(self, mock_github):
        """Test fetching PR information."""
        mock_pr = Mock()
        mock_pr.number = 42
        mock_pr.title = "Add Feature"
        mock_pr.body = "Description"
        mock_pr.labels = [Mock(name="feature")]
        mock_pr.patch = "diff --git..."
        mock_pr.merged = True
        mock_pr.merge_commit_sha = "abc123"
        mock_pr.created_at = "2024-01-01"
        mock_pr.merged_at = "2024-01-02"
        
        mock_file = Mock(filename="file.py")
        mock_pr.get_files.return_value = [mock_file]
        
        mock_repo = Mock()
        mock_repo.get_pull.return_value = mock_pr
        mock_github.return_value.get_repo.return_value = mock_repo
        
        client = GitHubClient("token", "owner/repo")
        pr_info = client.fetch_pr(42)
        
        assert pr_info["number"] == 42
        assert pr_info["title"] == "Add Feature"
        assert pr_info["merged"] is True

    @patch("navigator.github_client.Github")
    def test_get_repo_info(self, mock_github):
        """Test getting repository info."""
        mock_repo = Mock()
        mock_repo.name = "my-repo"
        mock_repo.full_name = "owner/my-repo"
        mock_repo.description = "Test repo"
        mock_repo.language = "Python"
        mock_repo.default_branch = "main"
        mock_repo.created_at = "2024-01-01"
        mock_repo.updated_at = "2024-01-02"
        
        mock_github.return_value.get_repo.return_value = mock_repo
        
        client = GitHubClient("token", "owner/my-repo")
        info = client.get_repo_info()
        
        assert info["name"] == "my-repo"
        assert info["language"] == "Python"


class TestIntegrationPipeline:
    """Integration tests for the complete pipeline."""

    @pytest.fixture
    def temp_env(self, monkeypatch, tmp_path):
        """Setup temporary environment."""
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        monkeypatch.setenv("GITHUB_TOKEN", "test-token")
        
        yield tmp_path

    def test_full_pipeline_with_mocks(self, temp_env):
        """Test the full pipeline with mocked external dependencies."""
        # This test demonstrates how the full pipeline would work
        writer = DocWriter(str(temp_env))
        writer.initialize_docs(
            tech_stack_content="# Tech Stack\n- Python",
            decisions_content="# Decisions\n",
            architecture_content="# Architecture\n",
        )
        
        # Check all files were created
        assert writer.read_file("TECH_STACK.md") == "# Tech Stack\n- Python"
        assert "Decisions" in writer.read_file("DECISIONS.md")
        assert "Architecture" in writer.read_file("ARCHITECTURE.md")
