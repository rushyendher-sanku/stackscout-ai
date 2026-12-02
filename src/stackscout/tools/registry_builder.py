from stackscout.tools.github_tools import GitHubTools
from stackscout.tools.models.tool_definition import ToolDefinition
from stackscout.tools.pypi_tools import PyPITools
from stackscout.tools.registry import ToolRegistry
from stackscout.tools.schemas.github_args import (
    IssueSearchArgs,
    RepositoryArgs,
    RepositoryListArgs,
    RepositorySearchArgs,
    RepositoryStateArgs,
)
from stackscout.tools.schemas.pypi_args import PackageInfoArgs


def build_tool_registry(github_tools: GitHubTools, pypi_tools: PyPITools) -> ToolRegistry:
    tool_registry = ToolRegistry()

    tool_registry.register(ToolDefinition(
        name="get_repository",
        description="Retrieve metadata for a public GitHub repository.",
        args_model=RepositoryArgs,
        handler=github_tools.get_repository
    ))

    tool_registry.register(ToolDefinition(
        name="get_recent_releases",
        description="List recent releases for a GitHub repository.",
        args_model=RepositoryListArgs,
        handler=github_tools.get_recent_releases,
    ))
    tool_registry.register(ToolDefinition(
        name="search_repositories",
        description="Search GitHub repositories by keywords and search qualifiers.",
        args_model=RepositorySearchArgs,
        handler=github_tools.search_repositories,
    ))
    tool_registry.register(ToolDefinition(
        name="get_recent_commits",
        description="List recent commits for a GitHub repository.",
        args_model=RepositoryListArgs,
        handler=github_tools.get_recent_commits,
    ))
    tool_registry.register(ToolDefinition(
        name="search_issues",
        description="Search issues within a GitHub repository, with an optional state filter.",
        args_model=IssueSearchArgs,
        handler=github_tools.search_issues,
    ))
    tool_registry.register(ToolDefinition(
        name="get_pull_requests",
        description="List recently updated pull requests and their merge timestamps when available.",
        args_model=RepositoryStateArgs,
        handler=github_tools.get_pull_requests,
    ))
    tool_registry.register(ToolDefinition(
        name="get_package_info",
        description="Retrieve PyPI metadata for the latest package release or a specified version.",
        args_model=PackageInfoArgs,
        handler=pypi_tools.get_package_info,
    ))

    return tool_registry
