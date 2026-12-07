"""Endpoints e autorização HTTP: encerramento_matricula."""

from fastapi import APIRouter
from backend.constants import MANAGEMENT
from backend.core import tx, user
from backend.services.matriculas import EncerramentoMatriculaService
from fastapi import Request


router = APIRouter()


class EncerramentoMatriculaController:
    @staticmethod
    @router.delete('/api/enrollments/{id}')
    def encerrar(id: int, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return EncerramentoMatriculaService.encerrar(c, id, u)
