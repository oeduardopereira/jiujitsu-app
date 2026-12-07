"""Endpoints e autorização HTTP: cancelamento_vinculo."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.matriculas import EndData
from backend.services.matriculas import CancelamentoVinculoService
from fastapi import Request


router = APIRouter()


class CancelamentoVinculoController:
    @staticmethod
    @router.post('/api/student/cancel')
    def cancelar(d:EndData,request:Request):
        with tx(True) as c: return CancelamentoVinculoService.cancelar(c,user(c,request,'ALUNO'))
