"""Endpoints e autorização HTTP: perfil."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.auth import ProfileData
from backend.services.auth import PerfilService
from fastapi import Request


router = APIRouter()


class PerfilController:
    @staticmethod
    @router.get('/api/profile')
    def consultar(request:Request):
        with tx() as c: return PerfilService.consultar(c,user(c,request))
    @staticmethod
    @router.put('/api/profile')
    def atualizar(d:ProfileData,request:Request):
        with tx(True) as c: return PerfilService.atualizar(c,user(c,request),d)
