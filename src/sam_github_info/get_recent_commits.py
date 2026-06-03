"""Tool for retrieving the most recent commits on a GitHub repository."""

import logging
from typing import Any, Dict, Optional

import yaml
from google.adk.tools import ToolContext

from .services import GitHubApiError, GitHubService

log = logging.getLogger(__name__)


async def get_recent_commits(
    owner: str,
    repo: str,
    limit: int = 5,
    branch: Optional[str] = None,
    tool_context: Optional[ToolContext] = None,
    tool_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Gets the most recent commits on a GitHub repository, including short SHA,
    author, first line of the commit message, and date.

    Args:
        owner (str): The repository owner (user or organization), e.g. "SolaceLabs".
        repo (str): The repository name, e.g. "solace-agent-mesh".
        limit (int): Number of commits to return (1-30), default is 5.
        branch (str): Optional branch name to read commits from. Defaults to the
            repository's default branch when omitted.
    """
    plugin_name = "sam-github-info"
    log_identifier = f"[{plugin_name}:get_recent_commits]"
    log.info(
        "%s Received owner: '%s', repo: '%s', limit: %s, branch: %s",
        log_identifier,
        owner,
        repo,
        limit,
        branch,
    )

    tool_config = tool_config or {}

    try:
        if not 1 <= limit <= 30:
            raise ValueError("limit must be between 1 and 30")

        service = GitHubService(api_token=tool_config.get("github_api_token"))
        commits = await service.get_recent_commits(
            owner, repo, limit=limit, branch=branch
        )

        result = [
            {
                "sha": c.sha,
                "author": c.author,
                "message": c.message,
                "date": c.date.isoformat() if c.date else None,
                "url": c.html_url,
            }
            for c in commits
        ]

        message = (
            f"Most recent {len(result)} commit(s) for {owner}/{repo}:\n\n"
            f"{yaml.dump(result, sort_keys=False)}"
        )
        return {"status": "success", "message": message, "result": result}

    except GitHubApiError as e:
        log.warning("%s GitHub API error: %s", log_identifier, e)
        return {"status": "error", "message": str(e)}
    except Exception as e:
        log.exception("%s Error getting recent commits: %s", log_identifier, e)
        return {
            "status": "error",
            "message": f"Error getting recent commits: {str(e)}",
        }
