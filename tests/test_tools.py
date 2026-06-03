"""Unit tests for the sam-github-info tool functions.

The GitHubService is patched so tests run fully offline with no network calls.
"""

from datetime import datetime, timezone

import pytest

from sam_github_info.get_recent_commits import get_recent_commits
from sam_github_info.get_repo_info import get_repo_info
from sam_github_info.search_issues import search_issues
from sam_github_info.services import (
    CommitInfo,
    GitHubApiError,
    IssueInfo,
    RepoInfo,
)

DT = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


# ----- get_repo_info -----------------------------------------------------------


@pytest.mark.asyncio
async def test_get_repo_info_success(mocker):
    fake = RepoInfo(
        full_name="SolaceLabs/solace-agent-mesh",
        description="An event-driven multi-agent AI framework",
        language="Python",
        stars=4753,
        forks=120,
        open_issues=42,
        topics=["ai", "event-driven"],
        license="Apache-2.0",
        homepage="https://solace.com",
        html_url="https://github.com/SolaceLabs/solace-agent-mesh",
        pushed_at=DT,
    )
    mocker.patch(
        "sam_github_info.get_repo_info.GitHubService.get_repo",
        mocker.AsyncMock(return_value=fake),
    )

    result = await get_repo_info("SolaceLabs", "solace-agent-mesh", tool_config={})

    assert result["status"] == "success"
    assert result["result"]["stars"] == 4753
    assert result["result"]["language"] == "Python"
    assert "solace-agent-mesh" in result["message"]


@pytest.mark.asyncio
async def test_get_repo_info_not_found(mocker):
    mocker.patch(
        "sam_github_info.get_repo_info.GitHubService.get_repo",
        mocker.AsyncMock(side_effect=GitHubApiError("Not found: /repos/foo/bar")),
    )

    result = await get_repo_info("foo", "bar", tool_config={})

    assert result["status"] == "error"
    assert "Not found" in result["message"]


# ----- get_recent_commits ------------------------------------------------------


@pytest.mark.asyncio
async def test_get_recent_commits_success(mocker):
    fake = [
        CommitInfo(
            sha="abc1234",
            author="Jane Dev",
            message="Add new feature",
            date=DT,
            html_url="https://github.com/o/r/commit/abc1234",
        )
    ]
    mocker.patch(
        "sam_github_info.get_recent_commits.GitHubService.get_recent_commits",
        mocker.AsyncMock(return_value=fake),
    )

    result = await get_recent_commits("o", "r", limit=1, tool_config={})

    assert result["status"] == "success"
    assert len(result["result"]) == 1
    assert result["result"][0]["sha"] == "abc1234"


@pytest.mark.asyncio
async def test_get_recent_commits_invalid_limit():
    result = await get_recent_commits("o", "r", limit=999, tool_config={})

    assert result["status"] == "error"
    assert "limit must be between" in result["message"]


# ----- search_issues -----------------------------------------------------------


@pytest.mark.asyncio
async def test_search_issues_success(mocker):
    fake = [
        IssueInfo(
            number=7,
            title="Crash on startup",
            state="open",
            is_pull_request=False,
            author="reporter",
            created_at=DT,
            html_url="https://github.com/o/r/issues/7",
        )
    ]
    mocker.patch(
        "sam_github_info.search_issues.GitHubService.search_issues",
        mocker.AsyncMock(return_value=fake),
    )

    result = await search_issues("o", "r", query="crash", tool_config={})

    assert result["status"] == "success"
    assert result["result"][0]["type"] == "issue"
    assert result["result"][0]["number"] == 7


@pytest.mark.asyncio
async def test_search_issues_invalid_state():
    result = await search_issues("o", "r", query="x", state="banana", tool_config={})

    assert result["status"] == "error"
    assert "state must be" in result["message"]
