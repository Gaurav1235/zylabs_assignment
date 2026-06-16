from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SessionCreate(BaseModel):
    company_name: str
    website: str
    objective: str


class SessionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    company_name: str
    website: str
    objective: str
    status: str
    created_at: datetime
    updated_at: datetime


class WorkflowRunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: str
    current_node: str | None = None
    iteration: int
    error: str | None = None
    started_at: datetime
    completed_at: datetime | None = None


class SessionDetail(SessionSummary):
    latest_run: WorkflowRunSummary | None = None
    report: dict | None = None


class WorkflowStepEvent(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    node_name: str
    status: str
    summary: str | None = None
    output_summary: dict | None = None
    created_at: datetime


class RunTriggerResponse(BaseModel):
    run: WorkflowRunSummary


class ChatMessageCreate(BaseModel):
    message: str


class ChatMessageSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: str
    content: str
    created_at: datetime
