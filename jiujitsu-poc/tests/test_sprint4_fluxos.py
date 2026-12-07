"""Verifica a delegação real entre os serviços/DAOs dos diagramas da Sprint 4."""
from test_api import client, login
from backend.repositories.agenda import AulaDAO, MatriculaDAO, TurmaDAO
from backend.repositories.alunos import AlunoDAO
from backend.repositories.gerentes import GerenteDAO, UsuarioDAO
from backend.repositories.graduacao import FaturaDAO, RegraGraduacaoDAO, GraduacaoDAO
from backend.repositories.presencas import PresencaDAO
from backend.services.agenda import AgendaService
from backend.services.gerentes import GerenteService
from backend.services.criptografia import CriptografiaService
from backend.services.matriculas import MatriculaService
from backend.services.aulas import ChamadaService
from backend.services.graduacao import RegraGraduacaoService, GraduacaoService


def trace(monkeypatch, *methods):
    calls = []
    for cls, name in methods:
        original = getattr(cls, name)
        def wrapper(*args, _original=original, _name=name, **kwargs):
            calls.append(_name)
            return _original(*args, **kwargs)
        monkeypatch.setattr(cls, name, staticmethod(wrapper))
    return calls


def test_v01_fluxo(client, monkeypatch):
    calls = trace(monkeypatch, (AgendaService, 'obterAgenda'), (AulaDAO, 'buscarDaSemana'), (MatriculaDAO, 'contarAtivasPorTurmas'))
    r = client.get('/api/public/agenda?class_id=1')
    assert r.status_code == 200 and r.json()['lessons']
    assert calls == ['obterAgenda', 'buscarDaSemana', 'contarAtivasPorTurmas']
    assert all(x['class_id'] == 1 for x in r.json()['lessons'])


def test_ad02_fluxo(client, monkeypatch):
    login(client, 'admin')
    calls = trace(monkeypatch, (GerenteService, 'criarGerente'), (GerenteService, 'validarCamposObrigatorios'), (GerenteService, 'validarUnicidade'), (UsuarioDAO, 'existeEmail'), (UsuarioDAO, 'existeCpf'), (UsuarioDAO, 'existeNomeUsuario'), (CriptografiaService, 'gerarHash'), (GerenteDAO, 'inserir'))
    data = dict(name='Gerente Teste', username='teste', email='teste@example.test', cpf='12345678900', password='Demo123!', phone='11999999999', birth='1995-01-01', hired='2025-01-01', salary_cents=100000, shift='Noite')
    assert client.post('/api/managers', json=data).status_code == 201
    assert calls == ['criarGerente', 'validarCamposObrigatorios', 'validarUnicidade', 'existeEmail', 'existeCpf', 'existeNomeUsuario', 'gerarHash', 'inserir']
    assert client.post('/api/managers', json={**data, 'email':'TESTE@example.test', 'cpf':'12345678901', 'username':'outro'}).status_code == 409


def test_g06_fluxo(client, monkeypatch):
    login(client, 'gerente')
    calls = trace(monkeypatch, (MatriculaService, 'matricular'), (TurmaDAO, 'buscarPorId'), (AlunoDAO, 'buscarPorId'), (MatriculaDAO, 'existeAtiva'), (MatriculaDAO, 'contarAtivasPorTurma'), (MatriculaDAO, 'salvar'))
    assert client.post('/api/enrollments', json={'student_id':8,'class_id':1}).status_code == 201
    assert calls == ['matricular', 'buscarPorId', 'buscarPorId', 'existeAtiva', 'contarAtivasPorTurma', 'salvar']
    calls.clear()
    assert client.post('/api/enrollments', json={'student_id':8,'class_id':1}).status_code == 409
    assert 'salvar' not in calls


def test_g10_fluxo(client, monkeypatch):
    login(client, 'gerente')
    calls = trace(monkeypatch, (RegraGraduacaoService, 'atualizarMinimoTreinos'), (RegraGraduacaoService, 'validarMinimoTreinos'), (RegraGraduacaoDAO, 'buscarRegra'), (RegraGraduacaoDAO, 'salvar'))
    assert client.put('/api/rules', json={'belt':'Branca','degree':0,'min_sessions':7}).status_code == 200
    assert calls == ['atualizarMinimoTreinos', 'validarMinimoTreinos', 'buscarRegra', 'salvar']
    assert next(x for x in client.get('/api/rules').json() if x['belt']=='Branca' and x['degree']==0)['min_sessions']==7


def test_p01_fluxo(client, monkeypatch):
    login(client, 'professor')
    calls = trace(monkeypatch, (ChamadaService, 'salvarPresencasEmLote'), (AulaDAO, 'buscarPorId'), (MatriculaDAO, 'buscarAtivasPorTurma'), (PresencaDAO, 'salvarLote'), (AulaDAO, 'finalizar'), (GraduacaoService, 'identificarAptos'))
    assert client.put('/api/lessons/9/attendance', json={'present_ids':[4,5,6]}).status_code == 200
    assert calls == ['salvarPresencasEmLote', 'buscarPorId', 'buscarAtivasPorTurma', 'salvarLote', 'finalizar', 'identificarAptos']
    assert client.put('/api/lessons/9/attendance', json={'present_ids':[4]}).status_code == 409


def test_p02_fluxo(client, monkeypatch):
    login(client, 'professor')
    assert client.put('/api/lessons/9/attendance', json={'present_ids':[4]}).status_code == 200
    calls = trace(monkeypatch, (GraduacaoService, 'graduar'), (GraduacaoService, 'avaliarElegibilidade'), (MatriculaDAO, 'buscarAtivaPorAlunoEProfessor'), (AlunoDAO, 'buscarPorId'), (FaturaDAO, 'existeEmAtraso'), (RegraGraduacaoDAO, 'buscarPorFaixaEGrau'), (GraduacaoDAO, 'salvar'), (AlunoDAO, 'atualizar'))
    assert client.post('/api/graduations', json={'student_id':4,'expected_belt':'Branca','expected_degree':0}).status_code == 201
    assert calls == ['graduar', 'avaliarElegibilidade', 'buscarAtivaPorAlunoEProfessor', 'buscarPorId', 'existeEmAtraso', 'buscarPorFaixaEGrau', 'salvar', 'atualizar']
