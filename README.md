# sam-github-info

A [Solace Agent Mesh](https://github.com/SolaceLabs/solace-agent-mesh) (SAM)
plugin that gives an agent access to live GitHub repository data. It exposes
three tools backed by the public GitHub REST API:

| Tool | Description |
|------|-------------|
| `get_repo_info` | Summary metadata for a repository — description, primary language, stars, forks, open issue count, topics, license, last push. |
| `get_recent_commits` | The most recent commits on a repository (short SHA, author, message, date). |
| `search_issues` | Search issues and pull requests in a repository using GitHub's search syntax. |

The agent participates in the Solace event mesh like any other SAM agent:
requests arrive over the broker, the LLM picks the right tool, the tool calls
GitHub, and the response is published back — fully asynchronous and decoupled.

## Why this plugin

It follows the same structure as the official
[`sam-geo-information`](https://github.com/SolaceLabs/solace-agent-mesh-core-plugins/tree/main/sam-geo-information)
core plugin: a `services.py` API wrapper, one module per tool, a `config.yaml`
agent definition, and a hatch-based `pyproject.toml`. Drop it into a SAM
deployment to add GitHub awareness to your agent mesh.

## Installation

```bash
# From a Solace Agent Mesh project, add the plugin:
sam plugin add sam-github-info --pip -u git+https://github.com/<your-account>/sam-github-info

# Or install locally for development:
pip install -e .
```

## Configuration

The agent is defined in [`config.yaml`](./config.yaml). Each tool reads an
optional `github_api_token` from its `tool_config`, wired to the
`GITHUB_API_TOKEN` environment variable.

| Variable | Required | Purpose |
|----------|----------|---------|
| `GITHUB_API_TOKEN` | No | GitHub personal access token. Without it, calls are limited to 60 requests/hour; with it, 5,000/hour. A token with `public_repo` scope is sufficient for public repositories. |
| `NAMESPACE` | Yes | SAM namespace for the agent. |
| `SOLACE_BROKER_URL` etc. | Yes | Standard SAM broker connection settings. |
| `LLM_SERVICE_*` | Yes | Standard SAM model settings. |

## Example interactions

> **User:** How many stars does SolaceLabs/solace-agent-mesh have, and what
> language is it written in?
>
> **Agent:** *(calls `get_repo_info`)* solace-agent-mesh has 4,753 stars and is
> primarily written in Python…

> **User:** Show me the last 3 commits on that repo.
>
> **Agent:** *(calls `get_recent_commits` with limit=3)* …

> **User:** Are there any open issues mentioning "rate limit"?
>
> **Agent:** *(calls `search_issues` with query="rate limit", state="open")* …

## Development

```bash
pip install -e .
pip install pytest pytest-asyncio pytest-mock
pytest
```

Tests patch the `GitHubService` layer, so they run offline with no network
access and no token required.

## License

Apache 2.0.
