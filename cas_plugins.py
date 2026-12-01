import os
import requests
import sys

from github import Github, Auth

import config
from config import cfg

AUTHOR_TO_SEARCH = "cas"

# Optional: Set GITHUB_TOKEN env var to avoid rate limits (60 req/hr unauthenticated vs 5,000/hr authenticated)
ENDPOINT_URL = "https://api.github.com"

HEADERS = {
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {cfg.github['token']}"
}


def has_commits_by_user(repo, author, limit = 30):
    """
    Case-insensitive substring search in the Git commit author data
    (not the parent GitHub Commit object).
    """
    if not author:
        raise ValueError("Git commit author is required")
    author = author.lower()

    commits = repo.get_commits()
    if limit < 1:
        limit = None

    for commit in commits[:limit]:
        git_author = commit.commit.author
        if not git_author:
            continue
        if author in git_author.name.lower():
            return True

    return False


def main():
    github_org = config.ORG_PLUGINS
    print(f"Fetching repositories for '{github_org}'...")
    token = Auth.Token(cfg.github['token'])
    gh = Github(auth=token)
    org = gh.get_organization(github_org)

    repos = org.get_repos()
    print("{0} plugin repositories found".format(repos.totalCount))
    print(f"\nScanning history for commits by '{AUTHOR_TO_SEARCH}'...")

    matching_repos = []
    for repo in repos:
        print(f"  {repo.name}... ", end="")
        if has_commits_by_user(repo, 'cas'):
            print("MATCH")
            matching_repos.append(repo.name)
        else:
            print("Not found")

    print(f"\nTotal repositories with commits by '{AUTHOR_TO_SEARCH}': {len(matching_repos)}\n")
    for name in sorted(matching_repos):
        print(f"{name} https://github.com/{github_org}/{name}")


if __name__ == "__main__":
    main()
