"""Modelos de entrada e saída (Pydantic) / esquema: matriculas."""

from dataclasses import dataclass

from pydantic import BaseModel
from typing import Literal, TypedDict


class Enrollment(BaseModel): student_id:int; class_id:int


class RequestData(BaseModel): class_id:int


class Decision(BaseModel): approve:bool


class EndData(BaseModel): confirm:Literal[True]


class OpcoesMatricula(TypedDict):
    students: list[dict]
    classes: list[dict]
    enrollments: list[dict]


@dataclass(frozen=True)
class Matricula:
    alunoId: int
    turmaId: int
