"""Modelos de entrada e saída (Pydantic) / esquema: graduacao."""

from dataclasses import dataclass, astuple

from pydantic import BaseModel, Field
from typing import TypedDict


class Rule(BaseModel): belt:str; degree:int; min_sessions:int=Field(gt=0)


class Graduation(BaseModel): student_id:int; exceptional:bool=False; target:str='next'; reason:str=''; expected_belt:str; expected_degree:int


class InformacaoRegraGraduacao(TypedDict):
    belt: str
    degree: int
    min_sessions: int


class DetalheGraduacaoDTO(TypedDict):
    id: int
    name: str
    active: int
    belt: str
    degree: int
    started: str
    count: int
    required: int | None
    overdue: bool
    eligible: bool
    next: tuple[str, int] | None
    lesson_ids: list[int]


# A listagem utiliza o mesmo detalhe completo, sem alterar o JSON da POC.
class ItemGraduacaoDTO(DetalheGraduacaoDTO):
    pass


@dataclass
class RegraGraduacao:
    faixaOrigem: str
    grauOrigem: int
    minimoTreinos: int | None = None

    def setMinimoTreinos(self, minimo):
        self.minimoTreinos = minimo


@dataclass(frozen=True)
class Graduacao:
    alunoId: int
    professorId: int
    faixaAnterior: str
    grauAnterior: int
    faixaResultante: str
    grauResultante: int
    tipo: str
    justificativa: str
    data: str

    def valores(self):
        return astuple(self)
