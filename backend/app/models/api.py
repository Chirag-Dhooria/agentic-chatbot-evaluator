from pydantic import BaseModel, Field

from app.models.evaluation import TargetConfig


class EvaluationRequest(BaseModel):
    objective: str = Field(
        ...,
        min_length=10,
        description="What the chatbot should be evaluated on.",
    )

    target_config: TargetConfig = Field(
        default_factory=lambda: TargetConfig(type="mock")
    )

    max_turns: int = Field(default=5, ge=1, le=20)


class EvaluationResponse(BaseModel):
    run_id: str
    status: str
    final_report: dict
    markdown_report: str