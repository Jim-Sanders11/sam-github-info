"""Service layer for talking to the GitHub REST API.

Wraps the public GitHub REST API (https://api.github.com). All calls run in a
thread executor so the async tool functions never block the event loop, mirroring
the pattern used by the sam-geo-information plugin's services module.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

from .requests_session import requests_session_manager

log = logging.getLogger(__name__)

GITHUB_API_BASE = "https://api.github.com"
DEFAULT_TIMEOUT = 15


@dataclass
class RepoInfo:
    full_name: str
    description: Optional[str]
    language: Optional[str]
    stars: int
    forks: int
    open_issues: int
    topics: List[str]
    license: Optional[str]
    homepage: Optional[str]
    html_url: str
    pushed_at: Optional[datetime]


@dataclass
class CommitInfo:
    sha: str
    author: Optional[str]
    message: str
    date: Optional[datetime]
    html_url: str


@dataclass
class IssueInfo:
    number: int
    title: str
    state: str
    is_pull_request: bool
    author: Optional[str]
    created_at: Optional[datetime]
    html_url: str


class GitHubApiError(Exception):
    """Raised when the GitHub API returns a non-success response."""


class GitHubService:
    """Thin wrapper around the GitHub REST API.

    Args:
        api_token: Optional GitHub personal access token. Unauthenticated requests
            are allowed but heavily rate limited (60 req/hr vs 5000 req/hr).
    """

    def __init__(self, api_token: Optional[str] = None):
        self._api_token = api_token
        self._session = requests_session_manager.get_session()

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self._api_token:
            headers["Authorization"] = f"Bearer {self._api_token}"
        return headers

    async def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{GITHUB_API_BASE}{path}"

        def _do_request():
            resp = self._session.get(
                url, headers=self._headers(), params=params, timeout=DEFAULT_TIMEOUT
            )
            if resp.status_code == 403 and "rate limit" in resp.text.lower():
                raise GitHubApiError(
                    "GitHub API rate limit exceeded. Provide a GITHUB_API_TOKEN to raise the limit."
                )
            if resp.status_code == 404:
                raise GitHubApiError(f"Not found: {path}")
            if not resp.ok:
                raise GitHubApiError(
                    f"GitHub API error {resp.status_code}: {resp.text[:200]}"
                )
            return resp.json()

        return await asyncio.to_thread(_do_request)

    @staticmethod
    def _parse_dt(value: Optional[str]) -> Optional[datetime]:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    async def get_repo(self, owner: str, repo: str) -> RepoInfo:
        data = await self._get(f"/repos/{owner}/{repo}")
        license_data = data.get("license") or {}
        return RepoInfo(
            full_name=data.get("full_name", f"{owner}/{repo}"),
            description=data.get("description"),
            language=data.get("language"),
            stars=data.get("stargazers_count", 0),
            forks=data.get("forks_count", 0),
            open_issues=data.get("open_issues_count", 0),
            topics=data.get("topics", []),
            license=license_data.get("spdx_id"),
            homepage=data.get("homepage"),
            html_url=data.get("html_url", ""),
            pushed_at=self._parse_dt(data.get("pushed_at")),
        )

    async def get_recent_commits(
        self, owner: str, repo: str, limit: int = 5, branch: Optional[str] = None
    ) -> List[CommitInfo]:
        params: Dict[str, Any] = {"per_page": max(1, min(limit, 30))}
        if branch:
            params["sha"] = branch
        data = await self._get(f"/repos/{owner}/{repo}/commits", params=params)
        commits: List[CommitInfo] = []
        for item in data:
            commit = item.get("commit", {})
            author = commit.get("author") or {}
            commits.append(
                CommitInfo(
                    sha=item.get("sha", "")[:7],
                    author=author.get("name"),
                    message=commit.get("message", "").splitlines()[0]
                    if commit.get("message")
                    else "",
                    date=self._parse_dt(author.get("date")),
                    html_url=item.get("html_url", ""),
                )
            )
        return commits

    async def search_issues(
        self, owner: str, repo: str, query: str, state: str = "open", limit: int = 5
    ) -> List[IssueInfo]:
        search_q = f"repo:{owner}/{repo} {query} state:{state}"
        params = {"q": search_q, "per_page": max(1, min(limit, 30))}
        data = await self._get("/search/issues", params=params)
        issues: List[IssueInfo] = []
        for item in data.get("items", []):
            user = item.get("user") or {}
            issues.append(
                IssueInfo(
                    number=item.get("number", 0),
                    title=item.get("title", ""),
                    state=item.get("state", ""),
                    is_pull_request="pull_request" in item,
                    author=user.get("login"),
                    created_at=self._parse_dt(item.get("created_at")),
                    html_url=item.get("html_url", ""),
                )
            )
        return issues
