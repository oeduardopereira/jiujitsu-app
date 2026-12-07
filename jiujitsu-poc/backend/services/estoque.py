"""Regras de negócio: estoque."""

from backend.core import fail, one, rows
from backend.db import audit, now


class EstoqueService:
    @staticmethod
    def consultar(c): return {'items':rows(c,'SELECT * FROM stock ORDER BY size,color'),'students':rows(c,"SELECT id,name FROM users WHERE role='ALUNO' AND active=1 ORDER BY name"),'sales':rows(c,'SELECT s.*,u.name student,t.size,t.color FROM sales s JOIN users u ON u.id=s.student_id JOIN stock t ON t.id=s.item_id ORDER BY s.id DESC')}
    @staticmethod
    def salvar(c,d,u,id=None):
        if not d.size.strip() or not d.color.strip(): fail('Informe tamanho e cor.')
        if id:
            if not c.execute('UPDATE stock SET size=?,color=?,quantity=? WHERE id=?',(d.size.strip(),d.color.strip(),d.quantity,id)).rowcount: fail('Item não encontrado.',404)
        else: id=c.execute('INSERT INTO stock(size,color,quantity) VALUES(?,?,?)',(d.size.strip(),d.color.strip(),d.quantity)).lastrowid
        audit(c,u['id'],'estoque.salvar',id); return {'id':id}
    @staticmethod
    def vender(c,d,u):
        if not one(c,"SELECT 1 FROM users WHERE id=? AND role='ALUNO' AND active=1",(d.student_id,)): fail('Aluno não encontrado.')
        if not c.execute('UPDATE stock SET quantity=quantity-? WHERE id=? AND quantity>=?',(d.quantity,d.item_id,d.quantity)).rowcount: fail('Estoque insuficiente ou item inexistente.',409)
        c.execute('INSERT INTO sales(item_id,student_id,quantity,actor,created) VALUES(?,?,?,?,?)',(d.item_id,d.student_id,d.quantity,u['id'],now().isoformat())); audit(c,u['id'],'estoque.venda',d.item_id); return {'ok':True}
