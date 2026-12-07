"""Regras de negócio: erros."""

import logging


class RegistroErroService:
    @staticmethod
    def registrar(operacao, status):
        logging.getLogger('tatame').warning('Operação %s retornou status %s', operacao, status)
