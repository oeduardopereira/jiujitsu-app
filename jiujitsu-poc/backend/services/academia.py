"""Regras de negócio: academia."""

from backend.core import fail, one
from backend.db import audit


class AcademiaService:
    @staticmethod
    def consultar(c):
        return one(c, 'SELECT name,address,logo FROM academy WHERE id=1')

    @staticmethod
    def atualizar(c,d,u):
        if not d.name.strip() or not d.address.strip():
            fail('Informe nome e endereço.')
        if len(d.logo) > 12:
            fail('Use até 12 caracteres para o símbolo da academia.')
        c.execute('UPDATE academy SET name=?,address=?,logo=?,provider=? WHERE id=1', (d.name.strip(), d.address.strip(), d.logo.strip(), 'Simulador local'))
        audit(c, u['id'], 'academia.editar', 1)
        return {'ok': True}
