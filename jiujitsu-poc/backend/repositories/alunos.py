"""Persistência de alunos, compartilhada por matrícula e graduação."""
from backend.core import one, rows


class AlunoDAO:
    @staticmethod
    def buscarAtivos(c):
        return rows(c, 'SELECT u.id,u.name,s.belt FROM students s JOIN users u ON u.id=s.id WHERE u.active=1 ORDER BY u.name')

    @staticmethod
    def buscarPorId(c, id):
        return one(c, 'SELECT s.*,u.name,u.active FROM students s JOIN users u ON u.id=s.id WHERE s.id=?', (id,))

    @staticmethod
    def atualizar(c, id, faixa, grau):
        c.execute('UPDATE students SET belt=?,degree=? WHERE id=?', (faixa, grau, id))
