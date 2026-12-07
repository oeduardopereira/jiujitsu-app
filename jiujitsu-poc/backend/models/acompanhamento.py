"""Modelos de entrada e saída (Pydantic) / esquema: acompanhamento."""

from pydantic import BaseModel, Field


class ObservationData(BaseModel): student_id:int; body:str=Field(min_length=1,max_length=2000)
