"""Endpoints e autorização HTTP: gerentes."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.pessoas import Manager
from backend.services.gerentes import GerenteService
from fastapi import Request


router = APIRouter()


class GerenteController:
    @staticmethod
    @router.get('/api/managers')
    def listar(request: Request, q: str=''):
        with tx() as c:
            user(c, request, 'ADMIN')
            return GerenteService.listar(c, q)

    @staticmethod
    @router.post('/api/managers', status_code=201)
    def criar(d: Manager, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return GerenteService.criar(c, d, u)

    @staticmethod
    @router.put('/api/managers/{id}')
    def atualizar(id: int, d: Manager, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return GerenteService.atualizar(c, id, d, u)

    @staticmethod
    @router.delete('/api/managers/{id}')
    def inativar(id: int, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return GerenteService.inativar(c, id, u)
