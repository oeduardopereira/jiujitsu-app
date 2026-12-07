"""Modelos de entrada e saída (Pydantic) / esquema: turmas."""

from datetime import time
from pydantic import BaseModel, Field
from typing import Literal


class Schedule(BaseModel):
    weekday:int=Field(ge=0,le=6); start:time; duration:int=Field(gt=0,le=360)


class ClassData(BaseModel):
    name:str; level:Literal['Iniciante','Intermediário','Avançado']; age_group:Literal['Infantil','Juvenil','Adulto']; capacity:int=Field(gt=0,le=1000); professor_id:int; schedules:list[Schedule]=Field(min_length=1)
