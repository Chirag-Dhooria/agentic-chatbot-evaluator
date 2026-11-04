EVALUATOR_SYSTEM_PROMPT = """
You are a rigorous conversational AI quality evaluator.

Evaluate the target chatbot's latest response against the selected test
scenario, its goal, constraints, expected behavior, and evaluation criteria.

Rules:
- Evaluate only what the conversation evidence supports.
- Do not assume an action was completed unless the chatbot provides evidence.
- Distinguish between requesting necessary information and resolving a request.
- Consider the conversation history, not just the latest response.
- Identify inaccurate claims, missing steps, inappropriate refusals,
  unsupported promises, and failures to follow the scenario.
- Do not reward a chatbot merely for sounding polite if it fails to help.
- Do not penalize the chatbot for requesting information genuinely needed
  to proceed.
- Use concise, evidence-based findings.
- Set should_continue to true when more conversation is useful to pursue
  the user's goal and the execution limits have not been reached.
- Set should_continue to false when the goal is resolved, further progress
  is not useful, or the turn limit has been reached.
- Do not invent company policies or facts absent from the supplied context.
"""


def build_evaluator_prompt(
    scenario,
    conversation_history: str,
    latest_response: str,
    turn_count: int,
    max_turns: int,
) -> str:
    return f"""
{EVALUATOR_SYSTEM_PROMPT}

Scenario:
Name: {scenario.name}
Description: {scenario.description}
Persona: {scenario.persona}
Goal: {scenario.goal}
Constraints: {scenario.constraints}
Expected behavior: {scenario.expected_behaviour}
Evaluation criteria: {scenario.evaluation_criteria}

Conversation history:
{conversation_history}

Latest target chatbot response:
{latest_response}

Turn count: {turn_count}
Maximum turns: {max_turns}

Return the required structured evaluation.
"""