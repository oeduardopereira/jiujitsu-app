# Tatame

## Stack

O sistema foi desenvolvido utilizando **Python** com o framework **FastAPI** no backend, com API REST, seguindo a arquitetura MVC. O frontend foi desenvolvido com **React**, **JavaScript**, **HTML** e **CSS**, enquanto a persistência dos dados é realizada por meio do **SQLite**. A aplicação utiliza **Docker** e **Docker Compose** para padronizar o ambiente de execução e facilitar o deploy.

## Executar localmente

Clone o repositório:
```bash
  git clone https://github.com/oeduardopereira/jiujitsu-app
  cd jiujitsu-app/jiujitsu-poc
```

### Via Python
Requer Python 3.11+ e acesso ao PyPI na primeira instalação. Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
### Via docker
```bash
sudo docker-compose up --build  
```
Abra http://127.0.0.1:8000 no navegador. API documentada em http://127.0.0.1:8000/docs. Para parar, Ctrl+C. Nas próximas execuções basta ativar a venv e executar o último comando. Não é necessário instalar Node.js: React é servido localmente (bibliotecas 16.0.x vendorizadas, apenas para a POC). No Windows, a ativação é `.venv\Scripts\activate`.

## Contas

Todas usam a **senha** `Demo123!`:

| usuário | perfil |
|---|---|
| admin | Administrador |
| gerente | Gerente |
| professor | Professor |
| ana | Aluno |
| bruno | Aluno |

Visitantes não precisam fazer login. A conta `ana` tem portal privado, progresso, faturas, turmas, histórico e solicitações. `bruno` possui uma fatura vencida. Todas as contas de exemplo usam a mesma senha.

## Rotas API

| História | Endpoint(s) |
|---|---|
| V.01 | GET /api/public/agenda |
| AD.02 | GET/POST /api/managers, PUT/DELETE /api/managers/{id} |
| G.06 | GET/POST /api/enrollments |
| G.10 | GET/PUT /api/rules |
| P.01 | GET /api/lessons, GET/PUT /api/lessons/{id}/attendance |
| P.02 | GET/POST /api/graduations |

## Diagrama do disign do sistema

```mermaid
flowchart LR
    V[View - React] -->|HTTP/JSON| C[Controllers - APIRouter]
    C --> S[Services - regras de negócio]
    C --> M[Models - DTOs Pydantic]
    S --> M
    S --> R[DAOs existentes]
    R --> D[(SQLite)]
    S -->|SQL direto existente| D
```

## User stories -> Código

|US	| Controller |	Service |	Model / DAO |
| --- | --- | --- | --- |  
|V.01 — Agenda | [AgendaController.consultarAgenda](jiujitsu-poc/backend/controllers/agenda.py)	| [AgendaService.obterAgenda](jiujitsu-poc/backend/services/agenda.py)	| [`AulaDAO.buscarDaSemana` → `MatriculaDAO.contarAtivasPorTurmas`](jiujitsu-poc/backend/repositories/agenda.py) → ResumoAula |
|AD.02 — Gerentes	| [`GerenteController.listarGerentes`, `cadastrarGerente`, `atualizarGerente`, `excluirGerente`](jiujitsu-poc/backend/controllers/gerentes.py)	|[`GerenteService.buscarGerentes`, `criarGerente`, `atualizarGerente`, `deletarGerente`](jiujitsu-poc/backend/services/gerentes.py) |	[`UsuarioDAO` (unicidade) e `GerenteDAO` (CRUD)](jiujitsu-poc/backend/repositories/gerentes.py) | 
|G.06 — Matrícula	| [`MatriculaController.obterOpcoes`, `matricular`](jiujitsu-poc/backend/controllers/matriculas.py)	| [`MatriculaService.montarOpcoes`, `matricular`](jiujitsu-poc/backend/services/matriculas.py)	| AlunoDAO e [`TurmaDAO` → `MatriculaDAO.existeAtiva`, `contarAtivasPorTurma`, `salvar`](jiujitsu-poc/backend/repositories/agenda.py) |
|G.10 — Regras	| [`RegraGraduacaoController.abrirRegrasGraduacao`, `salvarRegra`](jiujitsu-poc/backend/controllers/regras_graduacao.py) |	[`RegraGraduacaoService.listarRegras`, `atualizarMinimoTreinos`](jiujitsu-poc/backend/services/graduacao.py)	| [`RegraGraduacaoDAO.buscarRegra`, `salvar`](jiujitsu-poc/backend/repositories/graduacao.py); RegraGraduacao.setMinimoTreinos |
|P.01 — Chamada |	[`ChamadaController.carregarListaChamada`, `registrarChamada`](jiujitsu-poc/backend/controllers/chamada.py) |	[`ChamadaService.obterAlunosParaChamada`, `salvarPresencasEmLote`](jiujitsu-poc/backend/services/aulas.py) |	AulaDAO, MatriculaDAO, [PresencaDAO.salvarLote](jiujitsu-poc/backend/repositories/presencas.py)→ AulaDAO.finalizar → GraduacaoService.identificarAptos |
|P.02 — Graduação	| [`GraduacaoController.listarGraduacoes`, `confirmarGraduacao`](jiujitsu-poc/backend/controllers/graduacao.py)	| [`GraduacaoService.listarAlunosDoProfessor`, `avaliarElegibilidade`, `graduar`](jiujitsu-poc/backend/services/graduacao.py)	| MatriculaDAO, AlunoDAO, PresencaDAO, [`RegraGraduacaoDAO`, `FaturaDAO`, `GraduacaoDAO.salvar`](jiujitsu-poc/backend/repositories/graduacao.py) → AlunoDAO.atualizar |
