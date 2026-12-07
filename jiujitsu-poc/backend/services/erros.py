"""Regras de negócio: erros."""

import logging


class RegistroErroService:
    @staticmethod
    def registrarErro(operacao, status):
        logging.getLogger('tatame').warning('Operação %s retornou status %s', operacao, status)
