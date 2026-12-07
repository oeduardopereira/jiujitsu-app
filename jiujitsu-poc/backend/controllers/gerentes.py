"""Endpoints e autorização HTTP: gerentes."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.pessoas import Manager
from backend.services.gerentes import GerenteService
from fastapi import Request


router = APIRouter()


class GerenteController:
    @staticmethod
    @router.get('/api/managers', name='listar')
    def listarGerentes(request: Request, q: str=''):
        with tx() as c:
            user(c, request, 'ADMIN')
            return GerenteService.buscarGerentes(c, q)

    @staticmethod
    @router.post('/api/managers', status_code=201, name='criar')
    def cadastrarGerente(d: Manager, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return GerenteService.criarGerente(c, d, u)

    @staticmethod
    @router.put('/api/managers/{id}', name='atualizar')
    def atualizarGerente(id: int, d: Manager, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return GerenteService.atualizarGerente(c, id, d, u)

    @staticmethod
    @router.delete('/api/managers/{id}', name='inativar')
    def excluirGerente(id: int, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return GerenteService.deletarGerente(c, id, u)
