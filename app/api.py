"""Aggregate query API. Run with uvicorn app.api:app."""
from datetime import date
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.runtime import DB, ensure_demo, report
from app.research import counts, disclose, research

app = FastAPI(title="ClinData", description="Aggregate clinical research queries", version="1.0")


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse(status_code=422, content={"detail": "Invalid query parameters"})


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    diagnosis: str = Field(default="44054006", pattern=r"^\d{1,18}$")
    medication: str = Field(default="metformin", min_length=1, max_length=120)
    lab: str = Field(default="4548-4", pattern=r"^\d{1,8}-\d$")
    threshold: float = Field(default=5.7, allow_inf_nan=False)
    lab_unit: str = Field(default="%", min_length=1, max_length=40)
    min_age: int = Field(default=18, ge=0, le=9999)
    max_age: int = Field(default=9999, ge=0, le=9999)
    after: bool = True
    lab_from: date | None = None
    lab_to: date | None = None

    @model_validator(mode="after")
    def ranges(self):
        if self.min_age > self.max_age:
            raise ValueError("Age range is reversed")
        if self.lab_from and self.lab_to and self.lab_from > self.lab_to:
            raise ValueError("Date range is reversed")
        if self.lab == "4548-4" and self.lab_unit.strip() != "%":
            raise ValueError("HbA1c queries use normalized percent")
        return self


@app.get("/health")
def health():
    ensure_demo()
    return {"status": "ready"}


@app.get("/api/summary")
def summary():
    ensure_demo()
    return {"research": research(DB)}


@app.get("/api/data-quality")
def quality():
    return report()


@app.get("/api/normalization-report")
def normalization():
    data = report()
    return {"affected_rows": data["normalization"], "rules": data["normalization_rules"]}


@app.post("/api/query")
def query(request: Query):
    ensure_demo()
    result = counts(DB, **request.model_dump())
    return {"qualifying": disclose(result["qualifying"])}
