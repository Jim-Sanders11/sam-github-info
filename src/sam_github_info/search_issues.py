"""Tool for searching issues and pull requests in a GitHub repository."""

import logging
from typing import Any, Dict, Optional

import yaml
from google.adk.tools import ToolContext

from .services import GitHubApiError, GitHubService

log = logging.getLogger(__name__)


async def search_issues(
    owner: str,
    repo: str,
    query: str,
    state: str = "open",
    limit: int = 5,
    tool_context: Optional[ToolContext] = None,
    tool_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Searches issues and pull requests in a GitHub repository using GitHub's
    issue search syntax. Returns matching items with number, title, state,
    whether it is a pull request, author, and creation date.

    Args:
        owner (str): The repository owner (user or organization), e.g. "SolaceLabs".
        repo (str): The repository name, e.g. "solace-agent-mesh".
        query (str): Free-text search terms to match against issue titles and bodies.
        state (str): Filter by state, either "open" or "closed", default is "open".
        limit (int): Number of results to return (1-30), default is 5.
    """
    plugin_name = "sam-github-info"
    log_identifier = f"[{plugin_name}:search_issues]"
    log.info(
        "%s Received owner: '%s', repo: '%s', query: '%s', state: %s, limit: %s",
        log_identifier,
        owner,
        repo,
        query,
        state,
        limit,
    )

    tool_config = tool_config or {}

    try:
        if state.lower() not in ("open", "closed"):
            raise ValueError("state must be either 'open' or 'closed'")
        if not 1 <= limit <= 30:
            raise ValueError("limit must be between 1 and 30")

        service = GitHubService(api_token=tool_config.get("github_api_token"))
        issues = await service.search_issues(
            owner, repo, query=query, state=state.lower(), limit=limit
        )

        result = [
            {
                "number": i.number,
                "title": i.title,
                "state": i.state,
                "type": "pull_request" if i.is_pull_request else "issue",
                "author": i.author,
                "created_at": i.created_at.isoformat() if i.created_at else None,
                "url": i.html_url,
            }
            for i in issues
        ]

        message = (
            f"Found {len(result)} matching item(s) in {owner}/{repo} "
            f"for query '{query}' (state={state}):\n\n"
            f"{yaml.dump(result, sort_keys=False)}"
        )
        return {"status": "success", "message": message, "result": result}

    except GitHubApiError as e:
        log.warning("%s GitHub API error: %s", log_identifier, e)
        return {"status": "error", "message": str(e)}
    except Exception as e:
        log.exception("%s Error searching issues: %s", log_identifier, e)
        return {
            "status": "error",
            "message": f"Error searching issues: {str(e)}",
        }
