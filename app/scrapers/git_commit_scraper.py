"""
Git Commit Scraper - Fetches a webpage and commits it to a git repository if updated.
"""

import sys

sys.path.insert(0, "/app")

from base_scraper import BaseScraper
from typing import Dict, Any
import requests
import subprocess
import hashlib
import json
from pathlib import Path
from datetime import datetime
import re
import os


class GitCommitScraper(BaseScraper):
    """
    Scraper that fetches a webpage and commits it to a git repository if the content has changed.
    Automatically clones the remote repository and pushes changes.
    Useful for tracking changes to websites over time with full git history.
    """

    def __init__(
        self,
        output_path: str = "/app/output",
        url: str = "https://example.com",
        git_repo_url: str = "",
        git_token: str = "",
        git_user_name: str = "Scraper Bot",
        git_user_email: str = "scraper@example.com",
        keep_pattern: str = "",
        remove_pattern: str = "",
        **kwargs,
    ):
        """
        Initialize the Git Commit Scraper.

        Args:
            output_path: Directory where output will be saved
            url: URL of the webpage to scrape
            git_repo_url: Remote git repository URL (e.g., https://github.com/user/repo.git)
            git_token: Personal access token for authentication (optional, for HTTPS URLs)
            git_user_name: Git user name for commits
            git_user_email: Git user email for commits
            keep_pattern: Regex pattern to keep only matching data (empty string keeps everything)
            remove_pattern: Regex pattern to remove matching data (empty string removes nothing)
        """
        super().__init__(output_path=output_path, **kwargs)
        self.url = url
        self.git_repo_url = git_repo_url
        self.git_token = git_token
        self.git_user_name = git_user_name
        self.git_user_email = git_user_email
        self.keep_pattern = keep_pattern
        self.remove_pattern = remove_pattern
        self.filename = "scraped_content.html"

        # Derive local repo path from remote URL
        self.git_repo = self._get_local_repo_path()

    def _get_local_repo_path(self) -> Path:
        """
        Derive local repository path from remote URL.

        Examples:
            https://github.com/user/repo.git → /app/git_repos/user/repo
            git@github.com:user/repo.git → /app/git_repos/user/repo
        """
        if not self.git_repo_url:
            return Path("/app/git_repos/default")

        # Extract repo name from URL
        # Handle both HTTPS and SSH URLs
        match = re.search(
            r"(?:https://|git@)(?:github\.com[:/]|gitlab\.com[:/]|.*?[:/])(.+?)(?:\.git)?$",
            self.git_repo_url,
        )
        if match:
            repo_path = match.group(1).replace(":", "/")
            return Path(f"/app/git_repos/{repo_path}")

        return Path("/app/git_repos/default")

    def get_config_schema(self) -> Dict[str, Any]:
        """Define configurable parameters for this scraper."""
        return {
            "url": {
                "type": "string",
                "default": "https://example.com",
                "description": "URL of the webpage to scrape",
            },
            "git_repo_url": {
                "type": "string",
                "default": "",
                "description": "Remote git repository URL (e.g., https://github.com/user/repo.git or git@github.com:user/repo.git)",
            },
            "git_token": {
                "type": "string",
                "default": "",
                "description": "Personal access token for HTTPS authentication (leave empty for SSH or public repos)",
            },
            "git_user_name": {
                "type": "string",
                "default": "Scraper Bot",
                "description": "Git user name for commits",
            },
            "git_user_email": {
                "type": "string",
                "default": "scraper@example.com",
                "description": "Git user email for commits",
            },
            "keep_pattern": {
                "type": "string",
                "default": "",
                "description": "Regex pattern to keep only matching data (empty string keeps everything)",
            },
            "remove_pattern": {
                "type": "string",
                "default": "",
                "description": "Regex pattern to remove matching data (empty string removes nothing)",
            },
        }

    def _get_authenticated_url(self) -> str:
        """
        Get git repository URL with authentication token if provided.

        Returns:
            Authenticated URL for HTTPS repos, or original URL for SSH
        """
        if not self.git_repo_url:
            return ""

        # If token is provided and URL is HTTPS, inject token
        if self.git_token and self.git_repo_url.startswith("https://"):
            # Insert token into URL: https://TOKEN:x-oauth-basic@github.com/user/repo.git
            # Using token as username with empty password (x-oauth-basic is a placeholder)
            url = self.git_repo_url.replace(
                "https://", f"https://{self.git_token}:x-oauth-basic@"
            )
            return url

        return self.git_repo_url

    def _clone_git_repo(self) -> bool:
        """
        Clone remote git repository if it doesn't exist locally.

        Returns:
            True if successful, False otherwise
        """
        try:
            git_dir = self.git_repo / ".git"

            # If repo already exists, just update it
            if git_dir.exists():
                return True

            # Create parent directory
            self.git_repo.parent.mkdir(parents=True, exist_ok=True)

            # Get authenticated URL
            auth_url = self._get_authenticated_url()
            if not auth_url:
                self.last_error = "No git repository URL provided"
                return False

            # Set up environment to avoid interactive password prompts
            env = os.environ.copy()
            env["GIT_TERMINAL_PROMPT"] = "0"  # Disable interactive prompts
            env["GIT_ASKPASS"] = "echo"  # Use echo as askpass to prevent prompts
            env["GIT_ASKPASS_ALWAYS"] = "true"

            # Clone the repository
            subprocess.run(
                ["git", "clone", auth_url, str(self.git_repo)],
                check=True,
                capture_output=True,
                timeout=60,
                env=env,
                stdin=subprocess.DEVNULL,  # Prevent reading from stdin
            )

            # Configure git user for this repository
            subprocess.run(
                ["git", "config", "user.name", self.git_user_name],
                cwd=self.git_repo,
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "config", "user.email", self.git_user_email],
                cwd=self.git_repo,
                check=True,
                capture_output=True,
            )

            return True
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            self.last_error = f"Failed to clone git repo: {error_msg}"
            return False
        except Exception as e:
            self.last_error = f"Failed to clone git repo: {str(e)}"
            return False

    def _initialize_git_repo(self) -> bool:
        """
        Initialize or clone git repository.

        Returns:
            True if successful, False otherwise
        """
        try:
            git_dir = self.git_repo / ".git"

            # If remote URL is provided, clone it
            if self.git_repo_url:
                return self._clone_git_repo()

            # Otherwise, initialize a local repository
            self.git_repo.mkdir(parents=True, exist_ok=True)

            if not git_dir.exists():
                # Initialize new git repository
                subprocess.run(
                    ["git", "init"],
                    cwd=self.git_repo,
                    check=True,
                    capture_output=True,
                )

                # Configure git user for this repository
                subprocess.run(
                    ["git", "config", "user.name", self.git_user_name],
                    cwd=self.git_repo,
                    check=True,
                    capture_output=True,
                )
                subprocess.run(
                    ["git", "config", "user.email", self.git_user_email],
                    cwd=self.git_repo,
                    check=True,
                    capture_output=True,
                )

            return True
        except Exception as e:
            self.last_error = f"Failed to initialize git repo: {str(e)}"
            return False

    def _apply_regex_filters(self, content: str) -> str:
        """
        Apply regex pattern filters to the content.

        If keep_pattern is set, only keeps content matching the pattern.
        If remove_pattern is set, removes content matching the pattern.
        Both patterns can be used together (keep_pattern is applied first).

        Args:
            content: The content to filter

        Returns:
            Filtered content
        """
        try:
            # Apply keep_pattern first (if set)
            if self.keep_pattern:
                matches = re.findall(self.keep_pattern, content)
                content = "".join(matches)

            # Apply remove_pattern (if set)
            if self.remove_pattern:
                content = re.sub(self.remove_pattern, "", content)

            return content
        except re.error as e:
            self.last_error = f"Invalid regex pattern: {str(e)}"
            return content  # Return unfiltered content on regex error
        except Exception as e:
            self.last_error = f"Failed to apply regex filters: {str(e)}"
            return content  # Return unfiltered content on error

    def _fetch_webpage(self) -> tuple[str, bool]:
        """
        Fetch the webpage content.

        Returns:
            Tuple of (content, success)
        """
        try:
            response = requests.get(self.url, timeout=30)
            response.raise_for_status()
            content = response.text

            # Apply regex filters
            content = self._apply_regex_filters(content)

            return content, True
        except Exception as e:
            self.last_error = f"Failed to fetch webpage: {str(e)}"
            return "", False

    def _calculate_hash(self, content: str) -> str:
        """Calculate SHA256 hash of content."""
        return hashlib.sha256(content.encode()).hexdigest()

    def _content_changed(self, new_content: str) -> bool:
        """
        Check if content has changed by comparing hashes.

        Returns:
            True if content is different, False if same or no previous version
        """
        try:
            content_file = self.git_repo / self.filename
            if not content_file.exists():
                return True  # New content, no previous version

            with open(content_file, "r", encoding="utf-8") as f:
                old_content = f.read()

            old_hash = self._calculate_hash(old_content)
            new_hash = self._calculate_hash(new_content)

            return old_hash != new_hash
        except Exception as e:
            self.last_error = f"Failed to check content change: {str(e)}"
            return False

    def _save_content_to_repo(self, content: str) -> bool:
        """
        Save content to the git repository.

        Returns:
            True if successful, False otherwise
        """
        try:
            content_file = self.git_repo / self.filename
            with open(content_file, "w", encoding="utf-8") as f:
                f.write(content)
            return True
        except Exception as e:
            self.last_error = f"Failed to save content to repo: {str(e)}"
            return False

    def _commit_to_git(self, content: str) -> bool:
        """
        Commit the content to git.

        Returns:
            True if successful, False otherwise
        """
        try:
            # Stage the file
            subprocess.run(
                ["git", "add", self.filename],
                cwd=self.git_repo,
                check=True,
                capture_output=True,
            )

            # Create commit message with timestamp and URL
            timestamp = datetime.now().isoformat()
            commit_message = f"Change in scraped content around: {timestamp}"

            # Commit the changes
            subprocess.run(
                ["git", "commit", "-m", commit_message],
                cwd=self.git_repo,
                check=True,
                capture_output=True,
            )

            return True
        except subprocess.CalledProcessError as e:
            # Check if there's nothing to commit (no changes)
            if "nothing to commit" in e.stderr.decode():
                return True  # This is not an error
            self.last_error = f"Failed to commit to git: {str(e)}"
            return False
        except Exception as e:
            self.last_error = f"Failed to commit to git: {str(e)}"
            return False

    def _push_to_remote(self) -> bool:
        """
        Push commits to remote repository (if configured).

        Returns:
            True if successful or no remote configured, False on error
        """
        try:
            # Check if remote is configured
            result = subprocess.run(
                ["git", "remote", "-v"],
                cwd=self.git_repo,
                capture_output=True,
                text=True,
            )

            if not result.stdout.strip():
                # No remote configured, this is fine
                return True

            # If we have a token, update the remote URL with authentication
            if self.git_token and self.git_repo_url.startswith("https://"):
                auth_url = self._get_authenticated_url()
                subprocess.run(
                    ["git", "remote", "set-url", "origin", auth_url],
                    cwd=self.git_repo,
                    check=True,
                    capture_output=True,
                )

            # Determine the branch name (main or master)
            branch_result = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=self.git_repo,
                capture_output=True,
                text=True,
            )
            branch = branch_result.stdout.strip() or "main"

            # Set up environment to avoid interactive password prompts
            env = os.environ.copy()
            env["GIT_TERMINAL_PROMPT"] = "0"  # Disable interactive prompts
            env["GIT_ASKPASS"] = "echo"  # Use echo as askpass to prevent prompts
            env["GIT_ASKPASS_ALWAYS"] = "true"

            # Push to remote
            subprocess.run(
                ["git", "push", "-u", "origin", branch],
                cwd=self.git_repo,
                check=True,
                capture_output=True,
                timeout=30,
                env=env,
                stdin=subprocess.DEVNULL,  # Prevent reading from stdin
            )

            return True
        except subprocess.CalledProcessError as e:
            # Log the error but don't fail - local commit was successful
            error_msg = e.stderr.decode() if e.stderr else str(e)
            print(f"Warning: Failed to push to remote: {error_msg}")
            return True  # Don't fail if push fails, local commit is still valid
        except Exception as e:
            print(f"Warning: Failed to push to remote: {str(e)}")
            return True  # Don't fail if push fails, local commit is still valid

    def run(self) -> bool:
        """
        Execute the scraper.

        Returns:
            True if successful, False otherwise
        """
        try:
            # Initialize git repository
            if not self._initialize_git_repo():
                return False

            # Fetch webpage content
            content, success = self._fetch_webpage()
            if not success:
                return False

            # Check if content has changed
            if not self._content_changed(content):
                # Content hasn't changed, save metadata but don't commit
                metadata = {
                    "timestamp": datetime.now().isoformat(),
                    "url": self.url,
                    "status": "no_changes",
                    "message": "Content has not changed since last scrape",
                }
                self.save_output(metadata, f"{self.name}_metadata.json")
                return True

            # Save content to repository
            if not self._save_content_to_repo(content):
                return False

            # Commit to git
            if not self._commit_to_git(content):
                return False

            # Try to push to remote (non-blocking)
            self._push_to_remote()

            # Save metadata about the successful scrape
            metadata = {
                "timestamp": datetime.now().isoformat(),
                "url": self.url,
                "status": "committed",
                "message": "Content updated and committed to git",
                "git_repo": str(self.git_repo),
                "content_hash": self._calculate_hash(content),
            }
            self.save_output(metadata, f"{self.name}_metadata.json")

            return True

        except Exception as e:
            self.last_error = str(e)
            return False
