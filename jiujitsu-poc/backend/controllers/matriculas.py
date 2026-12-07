"""Endpoints e autorização HTTP: matriculas."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.matriculas import Enrollment
from backend.services.matriculas import MatriculaService
from fastapi import Request


router = APIRouter()


class MatriculaController:
    @staticmethod
    @router.get('/api/enrollments', name='listar')
    def obterOpcoes(request: Request):
        with tx() as c:
            user(c, request, 'ADMIN', 'GERENTE')
            return MatriculaService.montarOpcoes(c)

    @staticmethod
    @router.post('/api/enrollments', status_code=201)
    def matricular(d: Enrollment, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN', 'GERENTE')
            return MatriculaService.matricular(c, d, u)
