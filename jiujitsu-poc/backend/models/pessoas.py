"""Modelos de entrada e saída (Pydantic) / esquema: pessoas."""

from dataclasses import dataclass, astuple

from datetime import date
from typing import TypedDict
from pydantic import BaseModel, Field


class Manager(BaseModel):
    name:str; username:str; email:str; cpf:str; password:str=''; phone:str; birth:date; hired:date; salary_cents:int=Field(ge=0); shift:str


class Person(BaseModel):
    name:str; username:str; email:str; cpf:str; password:str=''; phone:str=''; birth:date; hired:date|None=None; salary_cents:int=Field(default=0,ge=0); belt:str='Branca'; degree:int=Field(default=0,ge=0,le=4); monthly_cents:int=Field(default=9000,ge=0); due_day:int=Field(default=10,ge=1,le=28); guardian_name:str=''; guardian_phone:str=''


class SalaryData(BaseModel): salary_cents:int=Field(ge=0,le=100000000)


class GerenteDTO(TypedDict):
    id: int
    name: str
    username: str
    email: str
    cpf: str
    phone: str
    birth: str
    hired: str
    salary_cents: int
    shift: str
    active: int


@dataclass
class Usuario:
    nomeCompleto: str
    nomeUsuario: str
    email: str
    cpf: str


@dataclass
class Gerente(Usuario):
    telefone: str
    dataNascimento: str
    dataAdmissao: str
    salario: int  # centavos
    turno: str

    def valores(self):
        return astuple(self)
