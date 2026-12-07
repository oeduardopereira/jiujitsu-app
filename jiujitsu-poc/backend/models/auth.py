"""Modelos de entrada e saída (Pydantic) / esquema: auth."""

from pydantic import BaseModel, Field


class Login(BaseModel): username:str; password:str


class ProfileData(BaseModel):
    name:str=Field(min_length=1,max_length=150)
    email:str=Field(min_length=3,max_length=200)
    current_password:str=''
    new_password:str=''


class ResetRequest(BaseModel): email:str=Field(max_length=200)


class ResetData(BaseModel): email:str; code:str; password:str=Field(min_length=8,max_length=128)
