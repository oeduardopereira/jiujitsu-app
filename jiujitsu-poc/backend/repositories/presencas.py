"""Persistência das presenças; a transação é controlada pelo Controller."""
from backend.core import rows


class PresencaDAO:
    @staticmethod
    def buscarPorAula(c, aulaId):
        return rows(c, 'SELECT a.student_id id,u.name,a.present FROM attendance a JOIN users u ON u.id=a.student_id WHERE a.lesson_id=? ORDER BY u.name', (aulaId,))

    @staticmethod
    def buscarNoCiclo(c, alunoId, inicio):
        return rows(c, 'SELECT a.lesson_id FROM attendance a JOIN lessons l ON l.id=a.lesson_id WHERE a.student_id=? AND a.present=1 AND l.starts>=? AND l.status<>?', (alunoId, inicio, 'Cancelada'))

    @staticmethod
    def salvarLote(c, presencas):
        for p in presencas:
            c.execute('INSERT INTO attendance VALUES(?,?,?) ON CONFLICT(lesson_id,student_id) DO UPDATE SET present=excluded.present', (p.aulaId, p.alunoId, int(p.presente)))
