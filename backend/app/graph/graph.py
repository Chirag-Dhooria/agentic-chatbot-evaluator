
from langgraph.graph import END, START, StateGraph

from app.graph.nodes import (
    initialize_run,
    initialize_conversation,
    plan_tests,
    select_scenario,
    validate_plan,
    generate_user_message,
    call_target_chatbot,
    evaluate_turn,
    route_after_evaluation,
    evaluate_scenario,
    save_scenario_result,
    route_after_scenario,
    aggregate_results,
    generate_final_report,

)

from app.graph.state import EvaluationState


def build_graph():
    graph = StateGraph(EvaluationState)

    graph.add_node("initialize_run", initialize_run)
    graph.add_node("plan_tests", plan_tests)
    graph.add_node("validate_plan", validate_plan)
    graph.add_node("select_scenario", select_scenario)
    graph.add_node("initialize_conversation", initialize_conversation)
    graph.add_node("generate_user_message", generate_user_message)
    graph.add_node("call_target_chatbot", call_target_chatbot)
    graph.add_node("evaluate_turn", evaluate_turn)
    graph.add_node("evaluate_scenario", evaluate_scenario)
    graph.add_node("save_scenario_result", save_scenario_result)
    graph.add_node("aggregate_results", aggregate_results)
    graph.add_node("generate_final_report", generate_final_report)


    graph.add_edge(START, "initialize_run")
    graph.add_edge("initialize_run", "plan_tests")
    graph.add_edge("plan_tests", "validate_plan")
    graph.add_edge("validate_plan", "select_scenario")
    graph.add_edge("select_scenario", "initialize_conversation")
    graph.add_edge("initialize_conversation", "generate_user_message")
    graph.add_edge("generate_user_message", "call_target_chatbot")
    graph.add_edge("call_target_chatbot", "evaluate_turn")
    graph.add_conditional_edges("evaluate_turn",
                               route_after_evaluation,
                               {
                                   "continue": "generate_user_message",
                                   "finish": "evaluate_scenario",
                               })
    graph.add_edge("evaluate_scenario", "save_scenario_result")
    graph.add_conditional_edges(
        "save_scenario_result",
        route_after_scenario,
        {
            "continue": "select_scenario",
            "finish": "aggregate_results",
        },
    )
    graph.add_edge("aggregate_results", "generate_final_report")
    graph.add_edge("generate_final_report", END)

    return graph.compile()