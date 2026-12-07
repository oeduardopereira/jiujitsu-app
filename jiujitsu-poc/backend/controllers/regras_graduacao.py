"""Endpoints e autorização HTTP: regras_graduacao."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.graduacao import Rule
from backend.services.graduacao import RegraGraduacaoService
from fastapi import Request


router = APIRouter()


class RegraGraduacaoController:
    @staticmethod
    @router.get('/api/rules', name='listar')
    def abrirRegrasGraduacao(request: Request):
        with tx() as c:
            user(c, request, 'ADMIN', 'GERENTE')
            return RegraGraduacaoService.listarRegras(c)

    @staticmethod
    @router.put('/api/rules', name='salvar')
    def salvarRegra(d: Rule, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN', 'GERENTE')
            return RegraGraduacaoService.atualizarMinimoTreinos(c, d, u)
