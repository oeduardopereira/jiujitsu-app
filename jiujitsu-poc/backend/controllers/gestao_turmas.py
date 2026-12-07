"""Endpoints e autorização HTTP: gestao_turmas."""

from fastapi import APIRouter
from backend.constants import MANAGEMENT
from backend.core import tx, user
from backend.models.turmas import ClassData
from backend.services.turmas import GestaoTurmaService
from fastapi import Request


router = APIRouter()


class GestaoTurmaController:
    @staticmethod
    @router.get('/api/manage/classes')
    def listar(request: Request):
        with tx() as c:
            user(c, request, *MANAGEMENT)
            return GestaoTurmaService.listar(c)

    @staticmethod
    @router.post('/api/manage/classes', status_code=201)
    def criar(d: ClassData, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return GestaoTurmaService.criar(c, d, u)

    @staticmethod
    @router.put('/api/manage/classes/{id}')
    def atualizar(id: int, d: ClassData, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return GestaoTurmaService.atualizar(c, id, d, u)

    @staticmethod
    @router.delete('/api/manage/classes/{id}')
    def inativar(id: int, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return GestaoTurmaService.inativar(c, id, u)
