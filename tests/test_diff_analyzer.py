"""
Unit tests for DiffAnalyzer
"""

import pytest
from navigator.diff_analyzer import DiffAnalyzer


@pytest.fixture
def analyzer():
    """Provide a fresh DiffAnalyzer instance for each test."""
    return DiffAnalyzer()


def test_empty_diff(analyzer):
    """Test that empty diff returns empty changes."""
    result = analyzer.analyze("")
    assert result["files_changed"] == []
    assert result["files_added"] == []
    assert result["files_deleted"] == []
    assert result["dependencies_added"] == []


def test_single_file_modification(analyzer):
    """Test parsing a simple file modification."""
    diff = """diff --git a/src/main.py b/src/main.py
index abc123..def456 100644
--- a/src/main.py
+++ b/src/main.py
@@ -10,3 +10,5 @@ def hello():
     print("Hello")
+    print("World")
+    return True
"""
    result = analyzer.analyze(diff)
    assert "src/main.py" in result["files_changed"]
    assert result["total_meaningful_lines"] == 2


def test_new_file_detection(analyzer):
    """Test detection of newly added files."""
    diff = """diff --git a/src/new_module.py b/src/new_module.py
new file mode 100644
index 0000000..abc123
--- /dev/null
+++ b/src/new_module.py
@@ -0,0 +1,5 @@
+def new_function():
+    return "Hello"
+
+if __name__ == "__main__":
+    print(new_function())
"""
    result = analyzer.analyze(diff)
    assert "src/new_module.py" in result["files_added"]
    # Empty lines are not counted as meaningful
    assert result["total_meaningful_lines"] == 4


def test_deleted_file_detection(analyzer):
    """Test detection of deleted files."""
    diff = """diff --git a/src/old_module.py b/src/old_module.py
deleted file mode 100644
index abc123..0000000
--- a/src/old_module.py
+++ /dev/null
@@ -1,3 +0,0 @@
-def old_function():
-    pass
"""
    result = analyzer.analyze(diff)
    assert "src/old_module.py" in result["files_deleted"]


def test_npm_dependency_extraction(analyzer):
    """Test extraction of npm dependencies from package.json."""
    diff = """diff --git a/package.json b/package.json
index abc123..def456 100644
--- a/package.json
+++ b/package.json
@@ -5,6 +5,8 @@
   "dependencies": {
+    "express": "^4.18.0",
+    "lodash": "^4.17.21",
     "react": "^18.0.0"
   }
"""
    result = analyzer.analyze(diff)
    assert len(result["dependencies_added"]) == 1
    assert result["dependencies_added"][0]["manager"] == "npm"
    assert "express@^4.18.0" in result["dependencies_added"][0]["libs"]
    assert "lodash@^4.17.21" in result["dependencies_added"][0]["libs"]


def test_pip_dependency_extraction(analyzer):
    """Test extraction of pip dependencies from requirements.txt."""
    diff = """diff --git a/requirements.txt b/requirements.txt
index abc123..def456 100644
--- a/requirements.txt
+++ b/requirements.txt
@@ -1,3 +1,5 @@
 Django==3.2.0
+flask==2.0.0
+jinja2>=3.0.0
 requests>=2.26.0
"""
    result = analyzer.analyze(diff)
    assert len(result["dependencies_added"]) == 1
    assert result["dependencies_added"][0]["manager"] == "pip"
    assert "flask==2.0.0" in result["dependencies_added"][0]["libs"]
    assert "jinja2>=3.0.0" in result["dependencies_added"][0]["libs"]


def test_lock_file_ignored(analyzer):
    """Test that lock files are not counted in meaningful changes."""
    diff = """diff --git a/package-lock.json b/package-lock.json
index abc123..def456 100644
--- a/package-lock.json
+++ b/package-lock.json
@@ -1000,7 +1000,7 @@
   "lodash": {
-    "version": "4.17.20",
+    "version": "4.17.21",
   }
"""
    result = analyzer.analyze(diff)
    assert result["total_meaningful_lines"] == 0


def test_multiple_dependent_files(analyzer):
    """Test analysis of multiple file changes."""
    diff = """diff --git a/src/app.py b/src/app.py
index 111..222 100644
--- a/src/app.py
+++ b/src/app.py
@@ -1,2 +1,3 @@
 from flask import Flask
+from flask_cors import CORS
 app = Flask(__name__)

diff --git a/requirements.txt b/requirements.txt
index 333..444 100644
--- a/requirements.txt
+++ b/requirements.txt
@@ -1,2 +1,3 @@
 flask==2.0.0
+flask-cors==3.0.10
 requests>=2.26.0
"""
    result = analyzer.analyze(diff)
    assert len(result["files_changed"]) == 2
    assert result["total_meaningful_lines"] >= 2


def test_summary_generation(analyzer):
    """Test that summary is generated correctly."""
    diff = """diff --git a/src/new.py b/src/new.py
new file mode 100644
index 0000000..abc123
--- /dev/null
+++ b/src/new.py
@@ -0,0 +1 @@
+print("new file")

diff --git a/package.json b/package.json
index abc123..def456 100644
--- a/package.json
+++ b/package.json
@@ -1,2 +1,3 @@
 {
+  "express": "^4.18.0",
   "react": "^18.0.0"
"""
    result = analyzer.analyze(diff)
    summary = result["raw_diff_summary"]
    assert "added" in summary or "modified" in summary
    # Check that dependencies are mentioned
    assert "1 dependencies added" in summary or "dependencies added" in summary
