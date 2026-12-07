"""Modelos de entrada e saída (Pydantic) / esquema: academia."""

from pydantic import BaseModel


class Academy(BaseModel):
    name:str; address:str; logo:str=''; provider:str='Simulador local'
