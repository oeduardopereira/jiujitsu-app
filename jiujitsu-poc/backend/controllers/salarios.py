"""Endpoints e autorização HTTP: salarios."""

from fastapi import APIRouter
from backend.constants import MANAGEMENT
from backend.core import tx, user
from backend.models.pessoas import SalaryData
from backend.services.salarios import SalarioService
from fastapi import Request


router = APIRouter()


class SalarioController:
    @staticmethod
    @router.get('/api/salaries')
    def listar(request:Request):
        with tx() as c: user(c,request,*MANAGEMENT); return SalarioService.listar(c)
    @staticmethod
    @router.put('/api/salaries/{id}')
    def alterar(id:int,d:SalaryData,request:Request):
        with tx(True) as c: return SalarioService.alterar(c,id,d,user(c,request,*MANAGEMENT))
