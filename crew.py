import os
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent
CREWAI_DATA_DIR = PROJECT_DIR / ".crewai_data"
os.environ["LOCALAPPDATA"] = str(CREWAI_DATA_DIR)
os.environ["XDG_DATA_HOME"] = str(CREWAI_DATA_DIR)
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
load_dotenv(PROJECT_DIR / ".env")

if os.getenv("GEMINI_API_KEY") and not os.getenv("GOOGLE_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]

import appdirs


def _project_user_data_dir(appname=None, appauthor=None, version=None, roaming=False):
    path = CREWAI_DATA_DIR
    if appauthor:
        path = path / str(appauthor)
    if appname:
        path = path / str(appname)
    if version:
        path = path / str(version)
    return str(path)


appdirs.user_data_dir = _project_user_data_dir

from crewai import Crew, Process

from agents import build_research_agent, writer_agent
from tasks import build_tasks


DEFAULT_REPO = "https://github.com/octocat/Hello-World"


def main():
    repo_url = input("Enter GitHub repository URL: ")
    research_agent = build_research_agent(repo_url)
    research_task, writing_task = build_tasks(repo_url, research_agent, writer_agent)

    crew = Crew(
        agents=[research_agent, writer_agent],
        tasks=[research_task, writing_task],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff()

    print("\nFINAL OUTPUT")
    print("=" * 50)
    print(result)


if __name__ == "__main__":
    main()
