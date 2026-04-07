"""
LLM Engine — Interface to Anthropic Claude API for documentation generation.

Handles all Claude API calls with structured prompts for each document type.
"""

from typing import Dict, Any, Optional
import json
from anthropic import Anthropic


class LLMEngine:
    """Generates documentation updates using Claude API."""

    def __init__(self, anthropic_key: str, model: str = "claude-sonnet-4-20250514", max_tokens: int = 800):
        """
        Initialize LLM engine.

        Args:
            anthropic_key: Anthropic API key
            model: Claude model to use
            max_tokens: Maximum tokens in response
        """
        self.client = Anthropic(api_key=anthropic_key)
        self.model = model
        self.max_tokens = max_tokens

    def suggest_tech_stack_update(
        self,
        current_content: str,
        pr_title: str,
        pr_description: str,
        diff_analysis: Dict[str, Any],
        pr_number: int = None,
    ) -> str:
        """
        Generate TECH_STACK.md update suggestion.

        Args:
            current_content: Current TECH_STACK.md content
            pr_title: Pull request title
            pr_description: Pull request description/body
            diff_analysis: Result from DiffAnalyzer.analyze()
            pr_number: Optional PR number for context

        Returns:
            NEW section to add to TECH_STACK.md, or "NO_UPDATE" if nothing changed
        """
        prompt = self._build_tech_stack_prompt(
            current_content, pr_title, pr_description, diff_analysis, pr_number
        )
        return self._call_claude(prompt)

    def suggest_decisions_entry(
        self,
        current_content: str,
        pr_title: str,
        pr_description: str,
        diff_analysis: Dict[str, Any],
        pr_number: int = None,
    ) -> str:
        """
        Generate DECISIONS.md entry suggestion.

        Args:
            current_content: Current DECISIONS.md content (for context)
            pr_title: Pull request title
            pr_description: Pull request description
            diff_analysis: Result from DiffAnalyzer.analyze()
            pr_number: Optional PR number

        Returns:
            New entry to append to DECISIONS.md, or "NO_UPDATE"
        """
        prompt = self._build_decisions_prompt(
            current_content, pr_title, pr_description, diff_analysis, pr_number
        )
        return self._call_claude(prompt)

    def suggest_architecture_update(
        self,
        current_content: str,
        pr_title: str,
        pr_description: str,
        diff_analysis: Dict[str, Any],
        pr_number: int = None,
    ) -> str:
        """
        Generate ARCHITECTURE.md update suggestion.

        Args:
            current_content: Current ARCHITECTURE.md content
            pr_title: Pull request title
            pr_description: Pull request description
            diff_analysis: Result from DiffAnalyzer.analyze()
            pr_number: Optional PR number

        Returns:
            Updated section or "NO_UPDATE"
        """
        prompt = self._build_architecture_prompt(
            current_content, pr_title, pr_description, diff_analysis, pr_number
        )
        return self._call_claude(prompt)

    def _build_tech_stack_prompt(
        self,
        current_content: str,
        pr_title: str,
        pr_description: str,
        diff_analysis: Dict[str, Any],
        pr_number: Optional[int],
    ) -> str:
        """Build prompt for TECH_STACK.md generation."""
        deps_added = diff_analysis.get("dependencies_added", [])
        deps_removed = diff_analysis.get("dependencies_removed", [])

        pr_ref = f"PR #{pr_number}" if pr_number else "this PR"

        prompt = f"""You are a technical documentation expert. Your task is to update a TECH_STACK.md file based on dependency changes in a Pull Request.

CURRENT TECH_STACK.md:
```
{current_content}
```

PULL REQUEST INFORMATION:
- Title: {pr_title}
- {pr_ref}
- Description: {pr_description}

DEPENDENCY CHANGES:
"""

        if deps_added:
            prompt += "\nDependencies ADDED:\n"
            for dep_group in deps_added:
                manager = dep_group.get("manager", "unknown")
                libs = dep_group.get("libs", [])
                prompt += f"  {manager}: {', '.join(libs)}\n"

        if deps_removed:
            prompt += "\nDependencies REMOVED:\n"
            for dep_group in deps_removed:
                manager = dep_group.get("manager", "unknown")
                libs = dep_group.get("libs", [])
                prompt += f"  {manager}: {', '.join(libs)}\n"

        prompt += f"""
FILES CHANGED: {diff_analysis.get('raw_diff_summary', 'N/A')}

TASK:
1. For each NEW dependency added, create a single markdown line:
   - **library_name** (version) - one sentence about what it does - Added in {pr_ref}

2. If dependencies were REMOVED, note under a "REMOVED" section:
   - library_name (version) - Removed in {pr_ref}

3. If NOTHING meaningful changed for TECH_STACK (e.g., only lock file changes, only internal refactoring), respond with exactly:
   NO_UPDATE

4. Do NOT include any preamble, no "Here's the update:" - only the markdown lines or "NO_UPDATE"

5. Match the existing formatting style from the current TECH_STACK.md

OUTPUT:
"""
        return prompt

    def _build_decisions_prompt(
        self,
        current_content: str,
        pr_title: str,
        pr_description: str,
        diff_analysis: Dict[str, Any],
        pr_number: Optional[int],
    ) -> str:
        """Build prompt for DECISIONS.md generation."""
        pr_ref = f"PR #{pr_number}" if pr_number else "this PR"

        prompt = f"""You are a technical documentation expert. Your task is to create an entry for a DECISIONS.md file based on a Pull Request.

CURRENT DECISIONS.md (for context):
```
{current_content}
```

PULL REQUEST INFORMATION:
- Title: {pr_title}
- {pr_ref}
- Description: {pr_description}

CHANGE SUMMARY:
{diff_analysis.get('raw_diff_summary', 'Files were modified')}

TASK:
1. Create a brief 2-3 sentence summary explaining WHAT changed and WHY (focus on intent, not implementation details).

2. Format exactly as:
## {pr_ref}
**Title**: {pr_title}
**Summary**: [2-3 sentences about the change and rationale]

3. If this PR is NOT significant enough to document (e.g., only formatting, only README updates, minor version bumps), respond with:
   NO_UPDATE

4. Do NOT include any preamble, just the markdown or "NO_UPDATE"

OUTPUT:
"""
        return prompt

    def _build_architecture_prompt(
        self,
        current_content: str,
        pr_title: str,
        pr_description: str,
        diff_analysis: Dict[str, Any],
        pr_number: Optional[int],
    ) -> str:
        """Build prompt for ARCHITECTURE.md generation."""
        pr_ref = f"PR #{pr_number}" if pr_number else "this PR"
        new_modules = diff_analysis.get("new_modules", [])
        modified_modules = diff_analysis.get("modified_modules", [])

        prompt = f"""You are a technical documentation expert. Your task is to update ARCHITECTURE.md based on structural changes in a Pull Request.

CURRENT ARCHITECTURE.md:
```
{current_content}
```

PULL REQUEST INFORMATION:
- Title: {pr_title}
- {pr_ref}
- Description: {pr_description}

STRUCTURAL CHANGES:
- New modules: {new_modules if new_modules else 'None'}
- Modified modules: {modified_modules if modified_modules else 'None'}
- Change summary: {diff_analysis.get('raw_diff_summary', 'N/A')}

TASK:
1. If NEW modules were added (e.g., a new service folder), add a description of what this module does and where it fits in the architecture.

2. If existing modules were MODIFIED in a way that changes the architecture (e.g., new layer added, major refactoring), update the relevant section.

3. If this PR does NOT represent a structural change (e.g., only modifies logic within existing modules), respond with:
   NO_UPDATE

4. Do NOT include any preamble, just the markdown update or "NO_UPDATE"

OUTPUT:
"""
        return prompt

    def _call_claude(self, prompt: str) -> str:
        """
        Call Claude API with prompt.

        Args:
            prompt: The prompt to send to Claude

        Returns:
            Claude's response text
        """
        message = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )

        return message.content[0].text.strip()
