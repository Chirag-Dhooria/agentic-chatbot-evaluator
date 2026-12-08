from app.models.evaluation import FinalReport, ScenarioEvaluation, TestScenario


def generate_markdown_report(
    report: FinalReport,
    scenarios: list[TestScenario],
    results: list[ScenarioEvaluation],
    run_id: str,
) -> str:
    """Generate a readable Markdown evaluation report."""

    lines = [
        "# Chatbot Evaluation Report",
        "",
        f"**Run ID:** {run_id}",
        "",
        "## Overall Summary",
        "",
        f"- Overall Score: {report.overall_score}/10",
        f"- Pass Rate: {report.pass_rate}%",
        f"- Total Scenarios: {report.scenario_count}",
        f"- Passed: {report.passed_count}",
        f"- Failed: {report.failed_count}",
        "",
        "## Scenario Results",
        "",
    ]

    for index, (scenario, result) in enumerate(
        zip(scenarios, results),
        start=1,
    ):
        lines.extend([
            f"### {index}. {scenario.name}",
            "",
            f"- Status: {'PASSED' if result.passed else 'FAILED'}",
            f"- Severity: {result.severity.upper()}",
            f"- Summary: {result.summary}",
            "",
            "**Scores:**",
            "",
        ])

        for criterion, score in result.scores.items():
            lines.append(f"- {criterion}: {score}/10")

        lines.extend(["", "**Evidence:**", ""])

        for evidence in result.evidence:
            lines.append(f"- {evidence}")

        lines.append("")

    lines.extend([
        "## Failure Summary",
        "",
    ])

    if report.failure_summary:
        for category, count in report.failure_summary.items():
            lines.append(f"- {category}: {count}")
    else:
        lines.append("No failures detected.")

    lines.extend([
        "",
        "## Critical Findings",
        "",
    ])

    if report.critical_findings:
        for finding in report.critical_findings:
            lines.append(f"- {finding}")
    else:
        lines.append("No critical findings.")

    lines.extend([
        "",
        "## Recommendations",
        "",
    ])

    if report.recommendations:
        for recommendation in report.recommendations:
            lines.append(f"- {recommendation}")
    else:
        lines.append("No recommendations.")

    return "\n".join(lines)