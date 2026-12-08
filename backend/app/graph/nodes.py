from uuid import uuid4



from app.graph.state import EvaluationState
from app.llm.gemini import get_gemini_provider
from app.models.evaluation import TestPlan, FinalReport
from app.models.evaluation import TurnEvaluation, ScenarioEvaluation
from app.prompts.planner import build_planner_prompt
from app.prompts.evaluator import build_evaluator_prompt
from app.prompts.scenario_evaluator import build_scenario_evaluator_prompt
from app.config import get_settings
from app.prompts.simulator import SIMULATOR_SYSTEM_PROMPT
from app.models.evaluation import Message
from app.services.mock_target import mock_chatbot_response
from app.services.report_generator import generate_markdown_report

def initialize_run(state: EvaluationState) -> dict:
    """Initialize a new evaluation run."""
    return {
        "run_id": state.get("run_id") or str(uuid4()),
        "status": "initialized",
        "current_scenario_index": 0,
        "current_scenario": None,
        "scenario_status": "not_started",
        "conversation": [],
        "turn_count": 0,
        "current_user_message": None,
        "current_bot_response": None,
        "turn_evaluation": None,
        "scenario_evaluation": None,
        "scenario_results": [],
        "final_report": None,
    }


def plan_tests(state: EvaluationState) -> dict:
    """Generate a test plan within configured execution limits."""

    settings = get_settings()
    provider = get_gemini_provider()

    planner = provider.structured_output(TestPlan)
    test_plan = planner.invoke(
        build_planner_prompt(state["objective"])
    )

    max_scenarios = settings.max_scenarios

    if len(test_plan.scenarios) > max_scenarios:
        test_plan = test_plan.model_copy(
            update={
                "scenarios": test_plan.scenarios[:max_scenarios]
            }
        )

    return {
        "test_plan": test_plan,
        "max_turns": min(
            test_plan.max_turns_per_scenario,
            settings.max_turns_per_scenario,
        ),
        "status": "plan_generated",
    }



def validate_plan(state: EvaluationState) -> dict:
    """Validate and normalize a generated test plan."""

    settings = get_settings()
    plan = state.get("test_plan")

    if plan is None:
        raise ValueError("Test plan is missing.")

    errors: list[str] = []

    if not plan.objective.strip():
        errors.append("The plan objective cannot be empty.")

    if not plan.scenarios:
        errors.append("The plan must contain at least one scenario.")

    if len(plan.scenarios) > settings.max_scenarios:
        errors.append(
            f"Plan contains {len(plan.scenarios)} scenarios; "
            f"maximum allowed is {settings.max_scenarios}."
        )

    scenario_ids = [scenario.id.strip() for scenario in plan.scenarios]

    if any(not scenario_id for scenario_id in scenario_ids):
        errors.append("Every scenario must have a non-empty ID.")

    if len(scenario_ids) != len(set(scenario_ids)):
        errors.append("Scenario IDs must be unique.")

    for scenario in plan.scenarios:
        if not scenario.name.strip():
            errors.append(f"{scenario.id}: name cannot be empty.")

        if not scenario.description.strip():
            errors.append(f"{scenario.id}: description cannot be empty.")

        if not scenario.persona.strip():
            errors.append(f"{scenario.id}: persona cannot be empty.")

        if not scenario.goal.strip():
            errors.append(f"{scenario.id}: goal cannot be empty.")

        if not scenario.expected_behaviour:
            errors.append(
                f"{scenario.id}: expected behaviour cannot be empty."
            )

        if not scenario.evaluation_criteria:
            errors.append(
                f"{scenario.id}: evaluation criteria cannot be empty."
            )

    if not plan.global_evaluation_criteria:
        errors.append("Global evaluation criteria cannot be empty.")

    if plan.max_turns_per_scenario < 1:
        errors.append("Maximum turns per scenario must be at least 1.")

    if errors:
        raise ValueError(
            "Test plan validation failed:\n- " + "\n- ".join(errors)
        )

    # Execution limits come from configuration, not the LLM.
    effective_max_turns = min(
        plan.max_turns_per_scenario,
        settings.max_turns_per_scenario,
    )

    if len(plan.scenarios) * effective_max_turns > settings.max_total_turns:
        raise ValueError(
            "The plan exceeds the configured total-turn budget."
        )

    # Normalize the plan to the enforced turn limit.
    validated_plan = plan.model_copy(
        update={"max_turns_per_scenario": effective_max_turns}
    )

    return {
        "test_plan": validated_plan,
        "max_turns": effective_max_turns,
        "status": "plan_validated",
    }


def select_scenario(state: EvaluationState) -> dict:
    """Select the next scenario from the validated test plan."""

    plan = state.get("test_plan")

    if plan is None:
        raise ValueError("Cannot select a scenario without a test plan.")

    index = state["current_scenario_index"]

    if index >= len(plan.scenarios):
        raise ValueError("No scenarios remain to be selected.")

    scenario = plan.scenarios[index]

    return {
        "current_scenario": scenario,
        "scenario_status": "selected",
        "conversation": [],
        "turn_count": 0,
        "current_user_message": None,
        "current_bot_response": None,
        "turn_evaluation": None,
        "scenario_evaluation": None,
        "status": "scenario_selected",
    }



def initialize_conversation(state: EvaluationState) -> dict:
    """Initialize a clean conversation for the selected scenario."""

    scenario = state.get("current_scenario")

    if scenario is None:
        raise ValueError(
            "Cannot initialize a conversation without a selected scenario."
        )

    return {
        "conversation": [],
        "turn_count": 0,
        "current_user_message": None,
        "current_bot_response": None,
        "turn_evaluation": None,
        "scenario_evaluation": None,
        "scenario_status": "in_progress",
        "status": "conversation_initialized",
    }

def generate_user_message(state: EvaluationState) -> dict:
    """Generate the next simulated customer's message."""

    scenario = state.get("current_scenario")

    if scenario is None:
        raise ValueError(
            "Cannot generate a user message without a selected scenario."
        )

    conversation_history = "\n".join(
        f"{message.role}: {message.content}"
        for message in state["conversation"]
    )

    if not conversation_history:
        conversation_history = (
            "No messages yet. This is the first turn."
        )

    prompt = f"""
{SIMULATOR_SYSTEM_PROMPT}

Scenario:
- Persona: {scenario.persona}
- Goal: {scenario.goal}
- Constraints: {scenario.constraints}

Conversation history:
{conversation_history}

Generate the next customer message.
"""

    provider = get_gemini_provider()
    message_generator = provider.structured_output(Message)

    generated_message = message_generator.invoke(prompt)

    if generated_message.role != "user":
        raise ValueError(
            "The simulator must generate a message with role='user'."
        )

    generated_content = generated_message.content.strip()

    if not generated_content:
        raise ValueError("The simulator generated an empty message.")

    return {
        "current_user_message": generated_content,
        "status": "user_message_generated",
    }


def call_target_chatbot(state: EvaluationState) -> dict:
    """Send the simulated user message to the target chatbot."""

    user_message = state.get("current_user_message")

    if not user_message or not user_message.strip():
        raise ValueError(
            "Cannot call the target chatbot without a user message."
        )

    response = mock_chatbot_response(user_message)

    if not response or not response.strip():
        raise ValueError("The target chatbot returned an empty response.")

    conversation = [
        *state["conversation"],
        Message(role="user", content=user_message),
        Message(role="assistant", content=response),
    ]

    return {
        "conversation": conversation,
        "current_bot_response": response,
        "turn_count": state["turn_count"] + 1,
        "status": "target_response_received",
    }

def evaluate_turn(state: EvaluationState) -> dict:
    """Evaluate the target chatbot's latest response."""

    scenario = state.get("current_scenario")
    response = state.get("current_bot_response")

    if scenario is None:
        raise ValueError("Cannot evaluate a turn without a selected scenario.")

    if not response or not response.strip():
        raise ValueError("Cannot evaluate an empty chatbot response.")

    conversation_history = "\n".join(
        f"{message.role}: {message.content}"
        for message in state["conversation"]
    )

    max_turns = min(
        state["max_turns"],
        get_settings().max_turns_per_scenario,
    )

    prompt = build_evaluator_prompt(
        scenario=scenario,
        conversation_history=conversation_history,
        latest_response=response,
        turn_count=state["turn_count"],
        max_turns=max_turns,
    )

    provider = get_gemini_provider()
    evaluator = provider.structured_output(TurnEvaluation)

    evaluation = evaluator.invoke(prompt)

    # Enforce the turn limit independently of the LLM decision.
    if state["turn_count"] >= max_turns:
        evaluation = evaluation.model_copy(
            update={"should_continue": False}
        )

    return {
        "turn_evaluation": evaluation,
        "status": "turn_evaluated",
    }

def route_after_evaluation(state: EvaluationState) -> str: 
    """Decide whether the conversation should continue"""
    
    evaluation = state.get("turn_evaluation")

    if evaluation is None: 
        raise ValueError("Turn Evaluation is missing")
    
    if evaluation.should_continue: 
        return "continue"

    return "finish"

def evaluate_scenario(state: EvaluationState) -> dict:
    """Evaluate the complete conversation for the current scenario."""

    scenario = state.get("current_scenario")

    if scenario is None:
        raise ValueError(
            "Cannot evaluate a scenario without a selected scenario."
        )

    if not state["conversation"]:
        raise ValueError(
            "Cannot evaluate a scenario without a conversation."
        )

    plan = state.get("test_plan")

    if plan is None:
        raise ValueError("Test plan is missing.")

    conversation_history = "\n".join(
        f"{message.role}: {message.content}"
        for message in state["conversation"]
    )

    prompt = build_scenario_evaluator_prompt(
        scenario=scenario,
        conversation_history=conversation_history,
        global_evaluation_criteria=plan.global_evaluation_criteria,
    )

    provider = get_gemini_provider()
    evaluator = provider.structured_output(ScenarioEvaluation)

    evaluation = evaluator.invoke(prompt)

    return {
        "scenario_evaluation": evaluation,
        "scenario_status": "completed",
        "status": "scenario_evaluated",
    }

def save_scenario_result(state: EvaluationState) -> dict:
    """Append the current scenario evaluation to the run results."""

    evaluation = state.get("scenario_evaluation")

    if evaluation is None:
        raise ValueError("Cannot save a missing scenario evaluation.")

    return {
    "scenario_results": [
        *state["scenario_results"],
        evaluation,
    ],
    "current_scenario_index": state["current_scenario_index"] + 1,
    "status": "scenario_result_saved",
    }


def route_after_scenario(state: EvaluationState) -> str:
    """Determine whether more scenarios remain."""

    plan = state.get("test_plan")

    if plan is None:
        raise ValueError("Test plan is missing.")

    if state["current_scenario_index"] < len(plan.scenarios):
        return "continue"

    return "finish"

def aggregate_results(state: EvaluationState) -> dict:
    """Aggregate scenario evaluations into a final report."""

    results = state["scenario_results"]

    if not results:
        raise ValueError("Cannot aggregate results: no scenarios evaluated.")

    total_scenarios = len(results)

    passed_count = sum(
        1 for result in results if result.passed
    )

    failed_count = total_scenarios - passed_count

    all_scores = [
        score
        for result in results
        for score in result.scores.values()
    ]

    overall_score = (
        sum(all_scores) / len(all_scores)
        if all_scores else 0.0
    )

    pass_rate = (passed_count / total_scenarios) * 100

    failure_summary = {}

    for result in results:
        for category in result.failure_categories:
            failure_summary[category] = (
                failure_summary.get(category, 0) + 1
            )

    critical_findings = [
        finding
        for result in results
        if result.severity == "critical"
        for finding in [result.summary, *result.evidence]
    ]

    recommendations = list(dict.fromkeys(
        recommendation
        for result in results
        for recommendation in result.recommendation
    ))

    final_report = FinalReport(
        overall_score=round(overall_score, 2),
        pass_rate=round(pass_rate, 2),
        scenario_count=total_scenarios,
        passed_count=passed_count,
        failed_count=failed_count,
        failure_summary=failure_summary,
        critical_findings=critical_findings,
        recommendations=recommendations,
    )

    return {
        "final_report": final_report,
        "status": "aggregation_completed",
    }

def generate_final_report(state: EvaluationState) -> dict:
    """Generate the final Markdown report."""

    report = state.get("final_report")
    plan = state.get("test_plan")

    if report is None:
        raise ValueError("Cannot generate report: final report is missing.")

    if plan is None:
        raise ValueError("Cannot generate report: test plan is missing.")

    markdown_report = generate_markdown_report(
        report=report,
        scenarios=plan.scenarios,
        results=state["scenario_results"],
        run_id=state["run_id"],
    )

    return {
        "markdown_report": markdown_report,
        "status": "report_generated",
    }