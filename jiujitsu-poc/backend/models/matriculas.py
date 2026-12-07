"""Modelos de entrada e saída (Pydantic) / esquema: matriculas."""

from pydantic import BaseModel
from typing import Literal


class Enrollment(BaseModel): student_id:int; class_id:int


class RequestData(BaseModel): class_id:int


class Decision(BaseModel): approve:bool


class EndData(BaseModel): confirm:Literal[True]
