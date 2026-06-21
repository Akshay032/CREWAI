import base64
import os
from typing import Any
from urllib.parse import urlparse

import requests
from crewai.tools import BaseTool
from pydantic import BaseModel, Field, PrivateAttr


class SmallRepoSearchInput(BaseModel):
    search_query: str = Field(..., description="Text to search for inside the configured GitHub repository")


class SmallGithubRepoSearchTool(BaseTool):
    name: str = "Small GitHub repository search"
    description: str = (
        "Searches text files inside one configured GitHub repository only. "
        "Use this to inspect README files, source code, configs, and docs without searching all of GitHub."
    )
    args_schema: type[BaseModel] = SmallRepoSearchInput
    repo: str
    max_files: int = 30
    max_file_bytes: int = 120_000
    _headers: dict[str, str] = PrivateAttr(default_factory=dict)
    _verify_ssl: bool = PrivateAttr(default=True)

    def __init__(self, repo_url: str, **kwargs: Any) -> None:
        repo = _normalize_repo(repo_url)
        super().__init__(repo=repo, **kwargs)
        token = os.getenv("GITHUB_TOKEN")
        self._verify_ssl = os.getenv("GITHUB_VERIFY_SSL", "true").lower() not in {"0", "false", "no"}
        self._headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "small-github-repo-search-tool",
        }
        if token:
            self._headers["Authorization"] = f"Bearer {token}"

    def _run(self, search_query: str) -> str:
        query = search_query.strip().lower()
        if not query:
            return "Please provide a non-empty search query."

        try:
            files = self._repo_files()
        except requests.RequestException as exc:
            return f"GitHub request failed for {self.repo}: {exc}"

        matches: list[str] = []

        for file_info in files[: self.max_files]:
            path = file_info.get("path", "")
            if not _looks_text_file(path):
                continue

            try:
                text = self._download_text_file(path)
            except requests.RequestException:
                continue

            if not text:
                continue

            for line_no, line in enumerate(text.splitlines(), start=1):
                if query in line.lower():
                    snippet = line.strip()[:240]
                    matches.append(f"{path}:{line_no}: {snippet}")
                    if len(matches) >= 20:
                        return "\n".join(matches)

        if matches:
            return "\n".join(matches)

        sampled = "\n".join(file.get("path", "") for file in files[:15])
        return f"No exact matches for '{search_query}'. Sampled files:\n{sampled}"

    def _repo_files(self) -> list[dict[str, Any]]:
        url = f"https://api.github.com/repos/{self.repo}/git/trees/HEAD?recursive=1"
        response = requests.get(url, headers=self._headers, timeout=20, verify=self._verify_ssl)
        response.raise_for_status()
        tree = response.json().get("tree", [])
        return [item for item in tree if item.get("type") == "blob"]

    def _download_text_file(self, path: str) -> str:
        url = f"https://api.github.com/repos/{self.repo}/contents/{path}"
        response = requests.get(url, headers=self._headers, timeout=20, verify=self._verify_ssl)
        response.raise_for_status()
        payload = response.json()

        if payload.get("size", 0) > self.max_file_bytes:
            return ""
        if payload.get("encoding") != "base64":
            return ""

        raw = base64.b64decode(payload.get("content", ""), validate=False)
        return raw.decode("utf-8", errors="ignore")


def build_github_search_tool(repo_url: str) -> SmallGithubRepoSearchTool:
    return SmallGithubRepoSearchTool(repo_url=repo_url)


def _normalize_repo(repo_url: str) -> str:
    value = repo_url.strip().removesuffix(".git").strip("/")
    if value.startswith("http://") or value.startswith("https://"):
        parsed = urlparse(value)
        parts = [part for part in parsed.path.split("/") if part]
    else:
        parts = [part for part in value.split("/") if part]

    if len(parts) < 2:
        raise ValueError("Use a GitHub repo like https://github.com/octocat/Hello-World or octocat/Hello-World")

    return f"{parts[0]}/{parts[1]}"


def _looks_text_file(path: str) -> bool:
    text_names = {"readme", "license", "dockerfile", "makefile"}
    text_extensions = {
        ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs", ".c", ".cpp",
        ".h", ".cs", ".php", ".rb", ".md", ".txt", ".json", ".yaml", ".yml",
        ".toml", ".ini", ".cfg", ".html", ".css", ".scss", ".sql", ".sh",
        ".ps1", ".bat", ".xml",
    }
    name = path.rsplit("/", 1)[-1].lower()
    if name in text_names:
        return True
    return any(name.endswith(ext) for ext in text_extensions)
