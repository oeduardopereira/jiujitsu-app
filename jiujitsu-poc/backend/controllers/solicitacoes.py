"""Endpoints e autorização HTTP: solicitacoes."""

from fastapi import APIRouter
from backend.constants import MANAGEMENT
from backend.core import tx, user
from backend.models.matriculas import Decision, RequestData
from backend.services.matriculas import SolicitacaoService
from fastapi import Request


router = APIRouter()


class SolicitacaoController:
    @staticmethod
    @router.post('/api/student/requests', status_code=201)
    def solicitar(d: RequestData, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ALUNO')
            return SolicitacaoService.solicitar(c, d, u)

    @staticmethod
    @router.get('/api/requests')
    def listar(request: Request):
        with tx() as c:
            user(c, request, *MANAGEMENT)
            return SolicitacaoService.listar(c)

    @staticmethod
    @router.post('/api/requests/{id}/decision')
    def decidir(id: int, d: Decision, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return SolicitacaoService.decidir(c, id, d, u)
