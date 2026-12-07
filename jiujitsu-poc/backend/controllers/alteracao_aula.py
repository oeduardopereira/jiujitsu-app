"""Endpoints e autorização HTTP: alteracao_aula."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.aulas import CancelData, MoveData
from backend.services.aulas import AlteracaoAulaService
from fastapi import Request


router = APIRouter()


class AlteracaoAulaController:
    @staticmethod
    @router.post('/api/lessons/{id}/cancel')
    def cancelar(id:int,d:CancelData,request:Request):
        with tx(True) as c: return AlteracaoAulaService.cancelar(c,id,d,user(c,request,'PROFESSOR'))
    @staticmethod
    @router.post('/api/lessons/{id}/move')
    def remarcar(id:int,d:MoveData,request:Request):
        with tx(True) as c: return AlteracaoAulaService.remarcar(c,id,d,user(c,request,'PROFESSOR'))
