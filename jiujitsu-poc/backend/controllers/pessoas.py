"""Endpoints e autorização HTTP: pessoas."""

from fastapi import APIRouter
from backend.constants import MANAGEMENT
from backend.core import tx, user
from backend.models.pessoas import Person
from backend.services.pessoas import CadastroPessoaService
from fastapi import Request


router = APIRouter()


class CadastroPessoaController:
    @staticmethod
    @router.get('/api/people/{kind}')
    def listar(kind: str, request: Request, q: str=''):
        with tx() as c:
            user(c, request, *MANAGEMENT)
            return CadastroPessoaService.listar(c, kind, q)

    @staticmethod
    @router.post('/api/people/{kind}', status_code=201)
    def criar(kind: str, d: Person, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return CadastroPessoaService.criar(c, kind, d, u)

    @staticmethod
    @router.put('/api/people/{kind}/{sid}')
    def atualizar(kind: str, sid: int, d: Person, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return CadastroPessoaService.atualizar(c, kind, sid, d, u)

    @staticmethod
    @router.delete('/api/people/{kind}/{sid}')
    def inativar(kind: str, sid: int, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return CadastroPessoaService.inativar(c, kind, sid, u)
