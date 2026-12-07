"""Endpoints e autorização HTTP: acompanhamento."""

from fastapi import APIRouter
from backend.constants import MANAGEMENT
from backend.core import tx, user
from backend.models.acompanhamento import ObservationData
from backend.services.acompanhamento import AcompanhamentoService
from fastapi import Request


router = APIRouter()


class AcompanhamentoController:
    @staticmethod
    @router.get('/api/professor/students')
    def listar(request:Request):
        with tx() as c: return AcompanhamentoService.listar(c,user(c,request,'PROFESSOR'))
    @staticmethod
    @router.get('/api/observations')
    def observacoes(request:Request):
        with tx() as c: return AcompanhamentoService.observacoes(c,user(c,request,'PROFESSOR',*MANAGEMENT))
    @staticmethod
    @router.post('/api/observations')
    def registrar(d:ObservationData,request:Request):
        with tx(True) as c: return AcompanhamentoService.registrar(c,d,user(c,request,'PROFESSOR'))
