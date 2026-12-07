"""Modelos de entrada e saída (Pydantic) / esquema: pessoas."""

from datetime import date
from pydantic import BaseModel, Field


class Manager(BaseModel):
    name:str; username:str; email:str; cpf:str; password:str=''; phone:str; birth:date; hired:date; salary_cents:int=Field(ge=0); shift:str


class Person(BaseModel):
    name:str; username:str; email:str; cpf:str; password:str=''; phone:str=''; birth:date; hired:date|None=None; salary_cents:int=Field(default=0,ge=0); belt:str='Branca'; degree:int=Field(default=0,ge=0,le=4); monthly_cents:int=Field(default=9000,ge=0); due_day:int=Field(default=10,ge=1,le=28); guardian_name:str=''; guardian_phone:str=''


class SalaryData(BaseModel): salary_cents:int=Field(ge=0,le=100000000)
