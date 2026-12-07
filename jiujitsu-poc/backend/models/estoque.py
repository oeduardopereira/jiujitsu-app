"""Modelos de entrada e saída (Pydantic) / esquema: estoque."""

from pydantic import BaseModel, Field


class StockData(BaseModel): size:str=Field(min_length=1,max_length=30); color:str=Field(min_length=1,max_length=40); quantity:int=Field(ge=0,le=10000)


class SaleData(BaseModel): item_id:int; student_id:int; quantity:int=Field(gt=0,le=1000)
