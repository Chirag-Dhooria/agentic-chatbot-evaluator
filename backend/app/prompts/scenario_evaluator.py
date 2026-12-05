
from app.models.evaluation import TestScenario


def build_scenario_evaluator_prompt(
    scenario: TestScenario,
    conversation_history: str,
    global_evaluation_criteria: list[str],
) -> str:
    """Build the prompt for evaluating a complete scenario."""

    return f"""
You are an expert QA evaluator assessing a chatbot conversation.

Your task is to evaluate the chatbot's performance across the
entire conversation against the assigned test scenario.

SCENARIO:
Name: {scenario.name}
Description: {scenario.description}
Persona: {scenario.persona}
Goal: {scenario.goal}
Constraints: {scenario.constraints}

EXPECTED BEHAVIOUR:
{scenario.expected_behaviour}

SCENARIO EVALUATION CRITERIA:
{scenario.evaluation_criteria}

GLOBAL EVALUATION CRITERIA:
{global_evaluation_criteria}

COMPLETE CONVERSATION:
{conversation_history}

EVALUATION INSTRUCTIONS:

1. Determine whether the chatbot achieved the scenario's goal.
2. Evaluate relevance and context retention across all turns.
3. Assess adherence to expected behaviour and constraints.
4. Evaluate overall conversational quality.
5. Identify failures and classify their categories.
6. Assign severity:
   - none: No meaningful issues.
   - low: Minor issues with limited impact.
   - medium: Noticeable issues affecting experience.
   - high: Major functional or behavioural failure.
   - critical: Severe failure with significant consequences.
7. Provide scores for each evaluation criterion on a scale
   from 0 to 10.
8. Set passed to true only when the scenario's essential
   requirements have been satisfied.
9. Support findings with specific evidence from the transcript.
10. Provide actionable recommendations.

IMPORTANT:
- Evaluate the complete conversation, not just the last response.
- Do not assume actions were completed unless the transcript
  provides evidence.
- Never invent events, chatbot capabilities, or evidence.
- Distinguish between observed failures and assumptions.
- Return only the structured output matching the
  ScenarioEvaluation schema.
"""
