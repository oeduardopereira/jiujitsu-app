"""Modelos de entrada e saída (Pydantic) / esquema: pagamentos."""

from datetime import date
from pydantic import BaseModel
from typing import Literal


class Payment(BaseModel):
    method:Literal['PIX','Boleto','Cartão','Dinheiro']; paid_date:date|None=None; outcome:Literal['success','failure']='success'
