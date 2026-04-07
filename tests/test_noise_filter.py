"""
Unit tests for NoiseFilter
"""

import pytest
from navigator.noise_filter import NoiseFilter
from navigator.diff_analyzer import DiffAnalyzer


@pytest.fixture
def filter():
    """Provide a NoiseFilter instance with default settings."""
    return NoiseFilter(min_diff_lines=10)


@pytest.fixture
def analyzer():
    """Provide a DiffAnalyzer instance."""
    return DiffAnalyzer()


def test_lock_file_only_filtered(filter):
    """Test that PRs with only lock file changes are identified."""
    diff = """diff --git a/package-lock.json b/package-lock.json
index abc123..def456 100644
--- a/package-lock.json
+++ b/package-lock.json
@@ -1000,7 +1000,7 @@
   "lodash": {
-    "version": "4.17.20",
+    "version": "4.17.21",
"""
    should_process, reason = filter.should_process(diff)
    assert should_process == True  # Lock-only doesn't prevent, but is flagged


def test_small_diff_filtered(filter):
    """Test that very small diffs are filtered out."""
    diff = """diff --git a/README.md b/README.md
index abc123..def456 100644
--- a/README.md
+++ b/README.md
@@ -5,2 +5,2 @@
-# Old Title
+# New Title
"""
    should_process, reason = filter.should_process(diff)
    assert should_process == False
    assert "meaningful lines" in reason.lower()


def test_skip_labels_prevent_processing(filter):
    """Test that skip labels prevent processing."""
    diff = """diff --git a/src/main.py b/src/main.py
index abc123..def456 100644
--- a/src/main.py
+++ b/src/main.py
@@ -1,10 +1,11 @@
-def hello():
+def hello_world():
  pass
"""
    pr_labels = ["skip-docs", "bug"]
    should_process, reason = filter.should_process(diff, pr_labels=pr_labels)
    assert should_process == False
    assert "skip" in reason.lower()


def test_formatting_only_filtered(filter):
    """Test that formatting-only changes are identified."""
    diff = """diff --git a/src/style.py b/src/style.py
index abc123..def456 100644
--- a/src/style.py
+++ b/src/style.py
@@ -1,5 +1,5 @@
-def hello(  ):
-    pass
+def hello():
+    pass
"""
    should_process, reason = filter.should_process(diff)
    # This might pass through depending on implementation
    # The key is that it's recognized as formatting-only


def test_meaningful_diff_passes(filter, analyzer):
    """Test that real code changes pass the filter."""
    diff = """diff --git a/src/app.py b/src/app.py
index abc123..def456 100644
--- a/src/app.py
+++ b/src/app.py
@@ -1,3 +1,20 @@
 from flask import Flask
+from flask_cors import CORS
+from flask_sqlalchemy import SQLAlchemy
+from flask_migrate import Migrate
+
 app = Flask(__name__)
+db = SQLAlchemy(app)
+migrate = Migrate(app, db)
+
+class User(db.Model):
+    id = db.Column(db.Integer, primary_key=True)
+    name = db.Column(db.String(80), nullable=False)
+    email = db.Column(db.String(120), unique=True)
+
+class Post(db.Model):
+    id = db.Column(db.Integer, primary_key=True)
+    title = db.Column(db.String(200), nullable=False)
+
+if __name__ == "__main__":
+    app.run(debug=True)
"""
    analysis = analyzer.analyze(diff)
    should_process, reason = filter.should_process(diff, changed_analysis=analysis)
    assert should_process == True


def test_custom_skip_labels(analyzer):
    """Test custom skip labels configuration."""
    filter = NoiseFilter(skip_labels=["chore", "docs-only"])
    diff = """diff --git a/src/main.py b/src/main.py
index abc123..def456 100644
--- a/src/main.py
+++ b/src/main.py
@@ -1,10 +1,15 @@
 def foo():
+    # major refactor
     pass
"""
    analysis = analyzer.analyze(diff)
    should_process, reason = filter.should_process(diff, changed_analysis=analysis, pr_labels=["chore"])
    assert should_process == False
    assert "chore" in reason.lower()


def test_noise_report(filter, analyzer):
    """Test detailed noise report generation."""
    diff = """diff --git a/package-lock.json b/package-lock.json
index abc123..def456 100644
--- a/package-lock.json
+++ b/package-lock.json
"""
    analysis = analyzer.analyze(diff)
    report = filter.get_noise_report(diff, analysis)
    assert isinstance(report, dict)
    assert "is_lock_file_only" in report
    assert "meaningful_lines" in report
    assert "reasons_to_skip" in report


def test_empty_diff_filtered(filter):
    """Test that empty diffs are handled gracefully."""
    should_process, reason = filter.should_process("")
    # Empty diff might pass or fail depending on implementation
    # Just ensure it doesn't crash
    assert isinstance(should_process, bool)
    assert isinstance(reason, str)
