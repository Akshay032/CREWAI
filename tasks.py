from crewai import Task


def build_tasks(repo_url: str, research_agent, writer_agent):
    research_task = Task(
        description=(
            f"Research this GitHub repository only: {repo_url}\n\n"
            "Use the GitHub search tool to inspect the README, important source files, "
            "project structure, dependencies, and examples. Do not search all of GitHub."
        ),
        expected_output=(
            "A concise technical research report with:\n"
            "- project purpose\n"
            "- main architecture or file structure\n"
            "- key features\n"
            "- important dependencies\n"
            "- 5 practical developer takeaways"
        ),
        agent=research_agent,
    )

    writing_task = Task(
        description=(
            "Convert the research report into a short Markdown blog post for developers. "
            "Keep it focused on this repository only."
        ),
        expected_output="A well-structured Markdown blog post.",
        agent=writer_agent,
        context=[research_task],
    )

    return research_task, writing_task
