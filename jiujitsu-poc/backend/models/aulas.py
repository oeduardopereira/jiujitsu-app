"""Modelos de entrada e saída (Pydantic) / esquema: aulas."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from datetime import date, time
from pydantic import BaseModel, Field
from typing import Literal, TypedDict


class Attendance(BaseModel): present_ids:list[int]


class LessonData(BaseModel):
    class_id:int; day:date; start:time; duration:int=Field(gt=0,le=360); kind:Literal['Regular','Extra']='Regular'


class CancelData(BaseModel): reason:str=Field(min_length=1,max_length=500)


class MoveData(BaseModel): day:date; start:str; duration:int=Field(gt=0,le=360)


class ItemChamadaDTO(TypedDict):
    id: int
    name: str
    present: int


class Aula(dict):
    """Registro de aula com regra de domínio; conserva as chaves SQLite/JSON."""
    def fase(self, at):
        start = datetime.fromisoformat(self['starts'])
        if self['confirmed'] or at >= start + timedelta(minutes=self['duration']):
            return 'past'
        if at < start:
            return 'future'
        return 'past' if self['status'] == 'Cancelada' else 'live'

    def podeRegistrarChamada(self, at):
        return self.fase(at) == 'live'


@dataclass(frozen=True)
class Presenca:
    aulaId: int
    alunoId: int
    presente: bool
