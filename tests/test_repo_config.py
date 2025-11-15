"""Tests for repository configuration."""

import subprocess

import pytest

from charcoal.config.repo_config import RepoConfig


@pytest.fixture
def temp_git_repo(tmp_path, monkeypatch):
    """Create a temporary git repository."""
    repo_dir = tmp_path / "test_repo"
    repo_dir.mkdir()
    git_dir = repo_dir / ".git"
    git_dir.mkdir()

    # Change to the repo directory
    monkeypatch.chdir(repo_dir)

    # Mock git commands
    original_run = subprocess.run

    def mock_git_run(cmd, *args, **kwargs):
        if cmd[0] == "git":
            if cmd[1:3] == ["rev-parse", "--git-common-dir"]:
                return type(
                    "Result",
                    (),
                    {"stdout": str(git_dir), "returncode": 0, "stderr": ""},
                )()
            elif cmd[1:3] == ["remote", "get-url"]:
                # Return a test remote URL
                return type(
                    "Result",
                    (),
                    {
                        "stdout": "https://github.com/test-owner/test-repo.git",
                        "returncode": 0,
                        "stderr": "",
                    },
                )()
        return original_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", mock_git_run)

    return repo_dir


@pytest.fixture
def repo_config_path(temp_git_repo):
    """Create a path for repo config."""
    return temp_git_repo / ".git" / ".graphite_repo_config"


class TestRepoConfigBasics:
    """Test basic repository configuration operations."""

    def test_load_creates_default_config(self, repo_config_path, monkeypatch):
        """Test that load() creates a new repo config with defaults."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        config = RepoConfig.load()

        assert config.data.trunk == "main"
        assert config.data.remote == "origin"
        assert repo_config_path.exists()

    def test_default_trunk_branch(self, repo_config_path, monkeypatch):
        """Test getting default trunk branch."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        config = RepoConfig.load()

        assert config.get_trunk_branch() == "main"

    def test_custom_trunk_branch(self, repo_config_path, monkeypatch):
        """Test setting custom trunk branch."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        config = RepoConfig.load()
        config.update(trunk="master")

        assert config.get_trunk_branch() == "master"

    def test_default_remote_name(self, repo_config_path, monkeypatch):
        """Test getting default remote name."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        config = RepoConfig.load()

        assert config.get_remote_name() == "origin"

    def test_custom_remote_name(self, repo_config_path, monkeypatch):
        """Test setting custom remote name."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        config = RepoConfig.load()
        config.update(remote="upstream")

        assert config.get_remote_name() == "upstream"


class TestRepoConfigGitHubUrlParsing:
    """Test GitHub URL parsing."""

    def test_parse_https_url(self):
        """Test parsing HTTPS GitHub URL."""
        url = "https://github.com/owner/repo.git"
        owner, name = RepoConfig._parse_github_url(url)

        assert owner == "owner"
        assert name == "repo"

    def test_parse_https_url_without_git_suffix(self):
        """Test parsing HTTPS GitHub URL without .git suffix."""
        url = "https://github.com/owner/repo"
        owner, name = RepoConfig._parse_github_url(url)

        assert owner == "owner"
        assert name == "repo"

    def test_parse_ssh_url(self):
        """Test parsing SSH GitHub URL."""
        url = "git@github.com:owner/repo.git"
        owner, name = RepoConfig._parse_github_url(url)

        assert owner == "owner"
        assert name == "repo"

    def test_parse_ssh_url_without_git_suffix(self):
        """Test parsing SSH GitHub URL without .git suffix."""
        url = "git@github.com:owner/repo"
        owner, name = RepoConfig._parse_github_url(url)

        assert owner == "owner"
        assert name == "repo"

    def test_parse_ssh_protocol_url(self):
        """Test parsing ssh:// protocol URL."""
        url = "ssh://git@github.com/owner/repo.git"
        owner, name = RepoConfig._parse_github_url(url)

        assert owner == "owner"
        assert name == "repo"

    def test_parse_github_enterprise_url(self):
        """Test parsing GitHub Enterprise URL."""
        url = "https://github.enterprise.com/owner/repo.git"
        owner, name = RepoConfig._parse_github_url(url)

        assert owner == "owner"
        assert name == "repo"

    def test_parse_invalid_url_returns_none(self):
        """Test that invalid URLs return None."""
        url = "not-a-valid-url"
        owner, name = RepoConfig._parse_github_url(url)

        assert owner is None
        assert name is None

    def test_parse_url_with_trailing_slash(self):
        """Test parsing URL with trailing slash."""
        url = "https://github.com/owner/repo/"
        owner, name = RepoConfig._parse_github_url(url)

        assert owner == "owner"
        assert name == "repo"


class TestRepoConfigGitHubInfo:
    """Test GitHub repository info retrieval."""

    def test_get_github_repo_info_from_cache(self, repo_config_path, monkeypatch):
        """Test getting GitHub info from cached config."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        config = RepoConfig.load()
        config.update(owner="cached-owner", name="cached-repo")

        owner, name = config.get_github_repo_info()

        assert owner == "cached-owner"
        assert name == "cached-repo"

    def test_get_github_repo_info_from_git_remote(self, repo_config_path, monkeypatch):
        """Test getting GitHub info from git remote."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        # Mock subprocess to return a GitHub URL
        def mock_run(cmd, *args, **kwargs):
            if cmd[0] == "git" and cmd[1:3] == ["remote", "get-url"]:
                return type(
                    "Result",
                    (),
                    {
                        "stdout": "https://github.com/test-owner/test-repo.git\n",
                        "returncode": 0,
                        "stderr": "",
                    },
                )()
            raise subprocess.CalledProcessError(1, cmd)

        monkeypatch.setattr(subprocess, "run", mock_run)

        config = RepoConfig.load()
        owner, name = config.get_github_repo_info()

        assert owner == "test-owner"
        assert name == "test-repo"

        # Verify it was cached
        assert config.data.owner == "test-owner"
        assert config.data.name == "test-repo"


class TestRepoConfigMergeSettings:
    """Test merge-when-ready settings."""

    def test_merge_when_ready_disabled_by_default(self, repo_config_path, monkeypatch):
        """Test that merge-when-ready is disabled by default."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        config = RepoConfig.load()

        assert config.should_merge_when_ready() is False

    def test_enable_merge_when_ready(self, repo_config_path, monkeypatch):
        """Test enabling merge-when-ready."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        config = RepoConfig.load()
        config.update(merge_when_ready=True)

        assert config.should_merge_when_ready() is True


class TestRepoConfigPersistence:
    """Test repository config persistence."""

    def test_config_persists_across_loads(self, repo_config_path, monkeypatch):
        """Test that config persists across loads."""
        monkeypatch.setattr(
            "charcoal.config.repo_config.get_repo_config_path", lambda: repo_config_path
        )

        config1 = RepoConfig.load()
        config1.update(trunk="develop", remote="upstream")

        # Reload config
        config2 = RepoConfig.load()

        assert config2.get_trunk_branch() == "develop"
        assert config2.get_remote_name() == "upstream"
