"""Modelos de entrada e saída (Pydantic) / esquema: graduacao."""

from pydantic import BaseModel, Field


class Rule(BaseModel): belt:str; degree:int; min_sessions:int=Field(gt=0)


class Graduation(BaseModel): student_id:int; exceptional:bool=False; target:str='next'; reason:str=''; expected_belt:str; expected_degree:int
