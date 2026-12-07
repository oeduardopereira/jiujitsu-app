"""Persistência de usuários e gerentes; exclusão lógica preserva histórico."""
from backend.core import rows, one


class GerenteDAO:
    @staticmethod
    def buscarPorFiltro(c, filtro):
        return rows(c, "SELECT id,name,username,email,cpf,phone,birth,hired,salary_cents,shift,active FROM users WHERE role='GERENTE' AND (name LIKE ? OR username LIKE ?) ORDER BY name", ('%' + filtro + '%', '%' + filtro + '%'))

    @staticmethod
    def buscarPorId(c, id):
        return one(c, "SELECT id FROM users WHERE id=? AND role='GERENTE'", (id,))

    @staticmethod
    def inserir(c, valores, senhaHash):
        return c.execute("INSERT INTO users(name,username,email,cpf,phone,birth,hired,salary_cents,shift,password,role) VALUES(?,?,?,?,?,?,?,?,?,?,'GERENTE')", (*valores.valores(), senhaHash)).lastrowid

    @staticmethod
    def atualizar(c, id, valores):
        return c.execute("UPDATE users SET name=?,username=?,email=?,cpf=?,phone=?,birth=?,hired=?,salary_cents=?,shift=? WHERE id=? AND role='GERENTE'", (*valores.valores(), id)).rowcount

    @staticmethod
    def deletar(c, id):
        return c.execute("UPDATE users SET active=0 WHERE id=? AND role='GERENTE'", (id,)).rowcount


class UsuarioDAO:
    @staticmethod
    def _existe(c, campo, valor, idIgnorado):
        # Identificadores SQL são fixos, definidos somente pelos métodos abaixo.
        return one(c, f'SELECT 1 FROM users WHERE {campo}=? AND (? IS NULL OR id<>?)', (valor, idIgnorado, idIgnorado)) is not None

    @staticmethod
    def existeEmail(c, email, idIgnorado=None):
        return UsuarioDAO._existe(c, 'email', email, idIgnorado)

    @staticmethod
    def existeCpf(c, cpf, idIgnorado=None):
        return UsuarioDAO._existe(c, 'cpf', cpf, idIgnorado)

    @staticmethod
    def existeNomeUsuario(c, nomeUsuario, idIgnorado=None):
        return UsuarioDAO._existe(c, 'username', nomeUsuario, idIgnorado)

    @staticmethod
    def alterarSenha(c, id, senhaHash):
        c.execute('UPDATE users SET password=? WHERE id=?', (senhaHash, id))

    @staticmethod
    def revogarSessoes(c, id):
        c.execute('DELETE FROM sessions WHERE user_id=?', (id,))
