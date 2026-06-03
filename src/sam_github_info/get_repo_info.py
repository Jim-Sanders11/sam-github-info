"""Tool for retrieving summary information about a GitHub repository."""

import logging
from typing import Any, Dict, Optional

import yaml
from google.adk.tools import ToolContext

from .services import GitHubApiError, GitHubService

log = logging.getLogger(__name__)


async def get_repo_info(
    owner: str,
    repo: str,
    tool_context: Optional[ToolContext] = None,
    tool_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Gets summary information about a GitHub repository, including its description,
    primary language, star and fork counts, open issue count, topics, and license.

    Args:
        owner (str): The repository owner (user or organization), e.g. "SolaceLabs".
        repo (str): The repository name, e.g. "solace-agent-mesh".
    """
    plugin_name = "sam-github-info"
    log_identifier = f"[{plugin_name}:get_repo_info]"
    log.info("%s Received owner: '%s', repo: '%s'", log_identifier, owner, repo)

    tool_config = tool_config or {}

    try:
        service = GitHubService(api_token=tool_config.get("github_api_token"))
        info = await service.get_repo(owner, repo)

        result = {
            "full_name": info.full_name,
            "description": info.description,
            "language": info.language,
            "stars": info.stars,
            "forks": info.forks,
            "open_issues": info.open_issues,
            "topics": info.topics,
            "license": info.license,
            "homepage": info.homepage,
            "url": info.html_url,
            "last_pushed": info.pushed_at.isoformat() if info.pushed_at else None,
        }

        message = f"Repository information for {info.full_name}:\n\n{yaml.dump(result, sort_keys=False)}"
        return {"status": "success", "message": message, "result": result}

    except GitHubApiError as e:
        log.warning("%s GitHub API error: %s", log_identifier, e)
        return {"status": "error", "message": str(e)}
    except Exception as e:
        log.exception("%s Error getting repository information: %s", log_identifier, e)
        return {
            "status": "error",
            "message": f"Error getting repository information: {str(e)}",
        }
