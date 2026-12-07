"""Regras de negócio: gerentes."""

import re
import sqlite3
from backend.repositories.gerentes import GerenteDAO, UsuarioDAO
from backend.services.criptografia import CriptografiaService
from backend.models.pessoas import GerenteDTO, Gerente
from backend.core import fail
from backend.db import audit, now


def manager_values(d, creating):
    cpf = re.sub('\\D', '', d.cpf)
    if not all((x.strip() for x in (d.name, d.username, d.email, d.phone, d.shift))) or len(cpf) != 11 or '@' not in d.email or (d.birth >= now().date()) or (d.hired < d.birth):
        fail('Confira os campos obrigatórios, CPF, e-mail e datas.')
    if (creating or d.password) and len(d.password) < 8:
        fail('A senha precisa ter pelo menos 8 caracteres.')
    return (d.name.strip(), d.username.strip(), d.email.strip().lower(), cpf, d.phone.strip(), str(d.birth), str(d.hired), d.salary_cents, d.shift.strip())


class GerenteService:
    @staticmethod
    def validarCamposObrigatorios(d, criando):
        return Gerente(*manager_values(d, criando))

    @staticmethod
    def validarUnicidade(c, valores, idIgnorado=None):
        _, username, email, cpf, *_ = valores.valores()
        if (UsuarioDAO.existeEmail(c, email, idIgnorado)
                or UsuarioDAO.existeCpf(c, cpf, idIgnorado)
                or UsuarioDAO.existeNomeUsuario(c, username, idIgnorado)):
            # Mesmo tratamento HTTP de violações UNIQUE da versão anterior.
            raise sqlite3.IntegrityError('Registro duplicado ou dados incompatíveis.')

    @staticmethod
    def buscarGerentes(c, q):
        return [GerenteDTO(**r) for r in GerenteDAO.buscarPorFiltro(c, q)]

    @staticmethod
    def criarGerente(c, d, u):
        v = GerenteService.validarCamposObrigatorios(d, True)
        GerenteService.validarUnicidade(c, v)
        id = GerenteDAO.inserir(c, v, CriptografiaService.gerarHash(d.password))
        audit(c, u['id'], 'gerente.criar', id)
        return {'id': id}

    @staticmethod
    def atualizarGerente(c, id, d, u):
        v = GerenteService.validarCamposObrigatorios(d, False)
        if not GerenteDAO.buscarPorId(c, id):
            fail('Gerente não encontrado.', 404)
        GerenteService.validarUnicidade(c, v, id)
        GerenteDAO.atualizar(c, id, v)
        if d.password:
            UsuarioDAO.alterarSenha(c, id, CriptografiaService.gerarHash(d.password))
            UsuarioDAO.revogarSessoes(c, id)
        audit(c, u['id'], 'gerente.editar', id)
        return {'ok': True}

    @staticmethod
    def deletarGerente(c, id, u):
        if not GerenteDAO.buscarPorId(c, id) or not GerenteDAO.deletar(c, id):
            fail('Gerente não encontrado.', 404)
        UsuarioDAO.revogarSessoes(c, id)
        audit(c, u['id'], 'gerente.inativar', id)
        return {'ok': True}
