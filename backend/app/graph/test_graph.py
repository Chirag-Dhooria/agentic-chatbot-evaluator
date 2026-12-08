from app.graph.graph import build_graph
from app.models.evaluation import TargetConfig


graph = build_graph()

initial_state = {
    "run_id": "",
    "status": "created",
    "target_config": TargetConfig(type="mock"),
    "objective": (
        "Evaluate whether a customer support chatbot handles "
        "refund requests correctly."
    ),
    "test_plan": None,
    "current_scenario_index": 0,
    "current_scenario": None,
    "scenario_status": "not_started",
    "conversation": [],
    "turn_count": 0,
    "max_turns": 5,
    "current_user_message": None,
    "current_bot_response": None,
    "turn_evaluation": None,
    "scenario_evaluation": None,
    "scenario_results": [],
    "final_report": None,
}

result = graph.invoke(initial_state)

print("\n--- DEBUG: FINAL GRAPH STATE ---")
print("Status:", result.get("status"))
print("Turn count:", result.get("turn_count"))
print("Current user message:", result.get("current_user_message"))
print("Bot response:", result.get("current_bot_response"))
print("Turn evaluation:", result.get("turn_evaluation"))
print("Available state keys:", list(result.keys()))

#assert result["status"] == "turn_evaluated"
assert result["turn_evaluation"] is not None
assert isinstance(result["turn_evaluation"].should_continue, bool)
assert 1 <= result["turn_count"] <= result["max_turns"]

print(f"User: {result['current_user_message']}")
print(f"Chatbot: {result['current_bot_response']}")
print(f"Goal progress: {result['turn_evaluation'].turn_progress}")
print(f"Behavior: {result['turn_evaluation'].chatbot_behaviour}")
print(f"Issues: {result['turn_evaluation'].detected_issues}")
print(f"Should continue: {result['turn_evaluation'].should_continue}")
print("Scenario index:", result["current_scenario_index"])
print("Scenarios planned:", len(result["test_plan"].scenarios))
print("Scenarios evaluated:", len(result["scenario_results"]))

for index, evaluation in enumerate(result["scenario_results"], start=1):
    print(f"\nScenario {index}")
    print("Passed:", evaluation.passed)
    print("Severity:", evaluation.severity)
    print("Summary:", evaluation.summary)
    print("Scores:", evaluation.scores)

print("\n--- FINAL REPORT ---")
print(result["final_report"].model_dump_json(indent=2))
print("\n--- MARKDOWN REPORT ---")
print(result.get("markdown_report"))