import os

from crewai import Agent

from tools import build_github_search_tool


DEFAULT_LLM = os.getenv(
    "CREW_LLM_MODEL",
    "gemini/gemini-2.5-flash"
)


def build_research_agent(repo_url: str) -> Agent:
    github_search = build_github_search_tool(repo_url)

    return Agent(
        role="Senior GitHub Researcher",
        goal=(
            "Research one small GitHub repository only. Extract the project's purpose, "
            "architecture, key files, dependencies, implementation patterns, and useful "
            "developer takeaways without searching all of GitHub."
        ),
        backstory=(
            "You are a practical GitHub researcher who reads repository code and docs, "
            "then turns that into concise technical insight for developers. You stay "
            "strictly scoped to the repository provided by the user."
        ),
        tools=[github_search],
        llm=DEFAULT_LLM,
        allow_delegation=False,
        verbose=True,
    )


writer_agent = Agent(
    role="Technical Content Writer",
    goal=(
        "Transform technical research findings into a clear, short Markdown blog post "
        "for developers."
    ),
    backstory=(
        "You write accurate developer articles from repository research. Your style is "
        "clear, practical, and beginner-friendly without losing technical precision."
    ),
    llm=DEFAULT_LLM,
    allow_delegation=False,
    verbose=False,
)
