from app.graph.state import EvaluationState
from app.models.api import EvaluationRequest


def create_initial_state(request: EvaluationRequest) -> EvaluationState:
    return {
        "run_id": "",
        "status": "created",
        "target_config": request.target_config,
        "objective": request.objective,
        "test_plan": None,
        "current_scenario_index": 0,
        "current_scenario": None,
        "scenario_status": "not_started",
        "conversation": [],
        "turn_count": 0,
        "max_turns": request.max_turns,
        "current_user_message": None,
        "current_bot_response": None,
        "turn_evaluation": None,
        "scenario_evaluation": None,
        "scenario_results": [],
        "markdown_report": None,
        "final_report": None,
    }