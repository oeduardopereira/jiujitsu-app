"""Modelos de entrada e saída (Pydantic) / esquema: aulas."""

from datetime import date, time
from pydantic import BaseModel, Field
from typing import Literal


class Attendance(BaseModel): present_ids:list[int]


class LessonData(BaseModel):
    class_id:int; day:date; start:time; duration:int=Field(gt=0,le=360); kind:Literal['Regular','Extra']='Regular'


class CancelData(BaseModel): reason:str=Field(min_length=1,max_length=500)


class MoveData(BaseModel): day:date; start:str; duration:int=Field(gt=0,le=360)
