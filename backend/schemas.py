from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)
    code: str = Field(min_length=1, max_length=30_000)
    explain_lines: bool = True
    top_k: int = Field(default=3, ge=1, le=6)


class TestRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)
    code: str = Field(min_length=1, max_length=20_000)
    tests: str = Field(min_length=1, max_length=10_000)
    timeout_seconds: int = Field(default=5, ge=1, le=10)


class GenerateTestsRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)
    code: str = Field(min_length=1, max_length=20_000)
    language: Literal["auto", "fr", "en"] = "auto"
    timeout_seconds: int = Field(default=5, ge=1, le=10)
    execute: bool = False


class FixRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)
    code: str = Field(min_length=1, max_length=20_000)
    detection_result: dict | None = None
    question: str | None = Field(default=None, max_length=2_000)
    language: Literal["auto", "fr", "en"] = "auto"


class MentorRequest(AnalyzeRequest):
    question: str | None = Field(default=None, max_length=2_000)
    top_k_docs: int = Field(default=5, ge=1, le=10)
    language: Literal["auto", "fr", "en"] = "auto"
