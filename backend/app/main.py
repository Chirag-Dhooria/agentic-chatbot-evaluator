from fastapi import FastAPI, HTTPException

from app.graph.graph import build_graph
from app.models.api import EvaluationRequest, EvaluationResponse
from app.services.state_factory import create_initial_state

app = FastAPI(
    title="Agentic Chatbot Evaluator",
    version="0.1.0",
)

graph = build_graph()


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/evaluate", response_model=EvaluationResponse)
def run_evaluation(request: EvaluationRequest) -> EvaluationResponse:
    initial_state = create_initial_state(request)
    result = graph.invoke(initial_state)

    final_report = result.get("final_report")

    if final_report is None:
        raise HTTPException(
            status_code=500,
            detail="Evaluation did not produce a final report.",
        )

    return EvaluationResponse(
        run_id=result["run_id"],
        status=result["status"],
        final_report=final_report.model_dump(),
        markdown_report=result["markdown_report"],
    )