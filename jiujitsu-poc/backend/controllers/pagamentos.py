"""Endpoints e autorização HTTP: pagamentos."""

from fastapi import APIRouter
from backend.constants import MANAGEMENT
from backend.core import tx, user
from backend.models.pagamentos import Payment
from backend.services.pagamentos import PagamentoService
from fastapi import Request


router = APIRouter()


class PagamentoController:
    @staticmethod
    @router.get('/api/finance')
    def listar_faturas(request: Request):
        with tx() as c:
            user(c, request, *MANAGEMENT)
            return PagamentoService.listar_faturas(c)

    @staticmethod
    @router.post('/api/student/invoices/{id}/pay')
    def simular(id: int, d: Payment, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ALUNO')
            return PagamentoService.simular(c, id, d, u)

    @staticmethod
    @router.post('/api/finance/{id}/pay')
    def registrar_manual(id: int, d: Payment, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return PagamentoService.registrar_manual(c, id, d, u)
