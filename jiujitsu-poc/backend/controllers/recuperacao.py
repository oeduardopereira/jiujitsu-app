"""Endpoints e autorização HTTP: recuperacao."""

from fastapi import APIRouter
import logging, smtplib
from backend.core import tx
from backend.models.auth import ResetData, ResetRequest
from backend.services.auth import RecuperacaoService


router = APIRouter()


class RecuperacaoController:
    @staticmethod
    @router.post('/api/password/request')
    def solicitar(d:ResetRequest):
        try:
            with tx(True) as c: RecuperacaoService.solicitar(c,d)
        except (OSError,smtplib.SMTPException): logging.exception('Falha no envio de recuperação')
        return {'ok':True,'message':'Se o endereço estiver cadastrado, enviaremos as instruções.'}
    @staticmethod
    @router.post('/api/password/reset')
    def redefinir(d:ResetData):
        with tx(True) as c: return RecuperacaoService.redefinir(c,d)
