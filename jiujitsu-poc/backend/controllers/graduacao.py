"""Endpoints e autorização HTTP: graduacao."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.graduacao import Graduation
from backend.services.graduacao import GraduacaoService
from fastapi import Request


router = APIRouter()


class GraduacaoController:
    @staticmethod
    @router.get('/api/graduations', name='listar')
    def listarGraduacoes(request: Request):
        with tx() as c:
            u = user(c, request, 'PROFESSOR')
            return GraduacaoService.listarAlunosDoProfessor(c, u)

    @staticmethod
    @router.post('/api/graduations', status_code=201, name='conceder')
    def confirmarGraduacao(d: Graduation, request: Request):
        with tx(True) as c:
            u = user(c, request, 'PROFESSOR')
            return GraduacaoService.graduar(c, d, u)
