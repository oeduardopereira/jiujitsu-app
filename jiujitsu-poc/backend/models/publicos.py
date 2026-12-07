"""Modelos de entrada e saída (Pydantic) / esquema: publicos."""

from pydantic import BaseModel


class ResumoAula(BaseModel):
    id:int; class_id:int; class_name:str; professor:str; starts:str; duration:int; status:str; kind:str; enrolled:int


# Nome anterior mantido para imports legados.
ResumoAulaDTO = ResumoAula


class ResumoTurmaDTO(BaseModel):
    id:int; name:str; level:str; age_group:str; professor:str; schedules:list[dict]
