# Sprint 4 — diagramas de projeto sincronizados com a POC v3

**Fonte:** código desta versão, não cópia do diagrama conceitual da Sprint 03. Os diagramas abaixo descrevem as classes e mensagens que realmente existem na implementação. Podem ser copiados para Mermaid Live Editor ou importados/reconstruídos no draw.io para substituir os respectivos diagramas de projeto do GDocs. Não substituem os DSS (nível de análise). O documento PDF do grupo não foi alterado.

## Convenções

- View: componentes React em `frontend/app.js`. `App` guarda estado e executa `api()` (função HTTP). As views das histórias originais recebem `app` como prop, delegando ações para `App`. As telas novas são renderizadas por `App.extraPage()`.
- Controller: classes FastAPI com métodos estáticos em `backend/main.py` e `backend/extra.py`, registradas como endpoints. Valida DTOs de entrada, controla autenticação/perfil e transação (`backend/core.py`) e delega a lógica ao Service.
- Model: classes Service, DTOs e DAOs (onde presentes), banco relacional SQLite em `backend/db.py`, consultas parametrizadas via `rows`, `one` ou `sqlite3.Connection.execute`. Para esta POC não existe uma classe Python de entidade para cada tabela; os registros são dicionários e as tabelas garantem persistência. Não desenhe DAOs inexistentes ou chamadas a métodos que o código não possui. `c` é a conexão transacional SQLite; `u` é o usuário autenticado, obtido pelo Controller, não enviado como identidade pelo navegador.
- As associações pontilhadas indicam dependências, não agregação/herança. Métodos estáticos são sublinhados na notação UML tradicional. Nos diagramas Mermaid, `$` indica método estático. Os atributos omitidos de React.Component e BaseModel são fornecidos pelas bibliotecas.
- Respostas de falha de domínio geram HTTP 4xx, falhas de persistência 409/500; o tratamento global registra status/operação com `RegistroErroService` e a view mostra mensagem amigável. Nos fluxos transacionais, `tx(True)` abre `BEGIN IMMEDIATE` e faz commit ou rollback. Os diagramas focam o fluxo principal e os alternativos relevantes.

## V.01 — Agenda pública

```mermaid
classDiagram
class AgendaView {
  +render()
}
class App {
  +load(page)
}
class AgendaController {
  +consultar_agenda(class_id, weekday, week)$
}
class AgendaService {
  +consultar_agenda(c, class_id, weekday, week)$
}
class AulaDAO {
  +consultar_semana(c, start, end)$
}
class MatriculaDAO {
  +contar_inscritos_por_turma(c)$
}
class ResumoAulaDTO {
  +int id
  +int class_id
  +str class_name
  +str professor
  +str starts
  +int duration
  +str status
  +str kind
  +int enrolled
}
class RegistroErroService {
  +registrar(operacao, status)$
}
AgendaView ..> App
App ..> AgendaController : HTTP GET
AgendaController ..> AgendaService
AgendaService ..> AulaDAO
AgendaService ..> MatriculaDAO
AgendaService ..> ResumoAulaDTO : cria
AgendaController ..> RegistroErroService : handler global
```

```mermaid
sequenceDiagram
actor V as Visitante
participant A as App / AgendaView
participant C as AgendaController
participant S as AgendaService
participant D as AulaDAO
participant M as MatriculaDAO
participant DB as SQLite
participant E as RegistroErroService
loop Consultar ou filtrar agenda
 V->>A: Escolher turma, dia ou semana
 A->>C: GET /api/public/agenda
 C->>S: consultar_agenda(c, class_id, weekday, week)
 S->>D: consultar_semana(c, start, end)
 D->>DB: SELECT aulas da semana
 DB-->>D: Registros
 D-->>S: Aulas
 S->>M: contar_inscritos_por_turma(c)
 M->>DB: SELECT COUNT agrupado por turma
 DB-->>M: Contagens
 M-->>S: mapa de quantidades
 alt Consulta concluída
  S->>S: Filtra aulas e cria ResumoAulaDTO
  S-->>C: semana e lista de DTOs
  C-->>A: 200 JSON
  alt Lista não vazia
   A-->>V: Agenda, professor e total de inscritos
  else Lista vazia
   A-->>V: Nenhuma aula agendada
  end
 else Falha técnica
  C->>E: registrar(operação, 500) via handler
  C-->>A: 500 JSON
  A-->>V: Mensagem de erro
 end
end
```

## V.02 — Turmas oferecidas

```mermaid
classDiagram
class TurmasView {
  +render()
}
class App {
  +load(page)
}
class TurmaController {
  +listar_turmas()$
}
class TurmaService {
  +listar_turmas_ativas(c)$
}
class TurmaDAO {
  +listar_ativas(c)$
}
class HorarioTurmaDAO {
  +listar(c, turma_id)$
}
class ResumoTurmaDTO {
 +int id
 +str name
 +str level
 +str age_group
 +str professor
 +list schedules
}
TurmasView ..> App
App ..> TurmaController : HTTP GET
TurmaController ..> TurmaService
TurmaService ..> TurmaDAO
TurmaService ..> HorarioTurmaDAO
TurmaService ..> ResumoTurmaDTO : cria
```

```mermaid
sequenceDiagram
actor V as Visitante
participant A as App / TurmasView
participant C as TurmaController
participant S as TurmaService
participant T as TurmaDAO
participant H as HorarioTurmaDAO
participant DB as SQLite
V->>A: Abrir Turmas
A->>C: GET /api/public/classes
C->>S: listar_turmas_ativas(c)
S->>T: listar_ativas(c)
T->>DB: SELECT turmas ativas
DB-->>T: Registros
T-->>S: Turmas
loop Cada turma
 S->>H: listar(c, turma_id)
 H->>DB: SELECT horários
 DB-->>H: Horários
 H-->>S: Horários
 S->>S: Criar ResumoTurmaDTO
end
S-->>C: Lista de DTOs
C-->>A: 200 JSON
A-->>V: Turmas ou lista vazia
```

## U.01 — Login

```mermaid
classDiagram
class App {
  +signIn(e)
}
class AuthController {
  +login(data, response)$
}
class Login {
  +str username
  +str password
}
class AuthService {
  +autenticar(c, username, password)$
}
App ..> AuthController : POST
AuthController ..> Login
AuthController ..> AuthService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant A as App
participant C as AuthController
participant S as AuthService
participant DB as SQLite
U->>A: Informar usuário e senha
A->>C: POST /api/login
C->>S: autenticar(c, username, password)
S->>DB: SELECT usuário
DB-->>S: Registro
S->>S: Verificar hash e status ativo
alt Credenciais válidas
 S->>DB: INSERT sessão expirável
 S-->>C: token e perfil
 C-->>A: 200 JSON + cookie HttpOnly
 A->>A: home(u) e nav(p)
 A-->>U: Área do perfil
else Inválidas ou inativo
 S-->>C: HTTPException 401
 C-->>A: Mensagem genérica
 A-->>U: Erro no login
end
```

## AD.02 — Gerenciar gerentes

```mermaid
classDiagram
class GerentesView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
GerentesView ..> App
class GerenteController {
  +listar(request, q)$
  +criar(d, request)$
  +atualizar(id, d, request)$
  +inativar(id, request)$
}
class GerenteService {
  +listar(c, q)$
  +criar(c, d, u)$
  +atualizar(c, id, d, u)$
  +inativar(c, id, u)$
}
App ..> GerenteController : HTTP
GerenteController ..> GerenteService
class Manager
GerenteController ..> Manager
```

```mermaid
sequenceDiagram
actor U as Administrador
participant A as App / View
participant C as GerenteController
participant S as GerenteService
participant DB as SQLite
U->>A: Executar ação
A->>C: POST /api/managers
C->>DB: Consultar sessão e perfil
C->>S: criar(c, d, u)
S->>S: Validar campos e unicidade
alt Operação válida
 S->>DB: INSERT users com hash de senha; INSERT audit
 DB-->>S: Resultado
 S-->>C: id do gerente
 C-->>A: JSON de sucesso
 A-->>U: Gerente cadastrado
else Erro de domínio ou autorização
 C-->>A: JSON de erro (4xx)
 A-->>U: Mensagem amigável
end
```

PUT /api/managers/{id} e DELETE /api/managers/{id} usam atualizar e inativar; GET usa listar.

## G.06 — Matricular aluno

```mermaid
classDiagram
class MatriculasView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
MatriculasView ..> App
class MatriculaController {
  +listar(request)$
  +matricular(d, request)$
}
class MatriculaService {
  +listar(c)$
  +matricular(c, d, u)$
}
App ..> MatriculaController : HTTP
MatriculaController ..> MatriculaService
class Enrollment
MatriculaController ..> Enrollment
```

```mermaid
sequenceDiagram
actor U as Gerente
participant A as App / View
participant C as MatriculaController
participant S as MatriculaService
participant DB as SQLite
U->>A: Executar ação
A->>C: POST /api/enrollments
C->>DB: Consultar sessão e perfil
C->>S: matricular(c, d, u)
S->>S: Validar aluno e turma ativos, vaga e duplicidade
alt Operação válida
 S->>DB: INSERT ou reativar enrollments; INSERT audit
 DB-->>S: Resultado
 S-->>C: ok
 C-->>A: JSON de sucesso
 A-->>U: Matrícula efetuada
else Erro de domínio ou autorização
 C-->>A: JSON de erro (4xx)
 A-->>U: Mensagem amigável
end
```

GET /api/enrollments disponibiliza alunos, turmas e matrículas.

## G.10 — Regras de graduação

```mermaid
classDiagram
class RegrasView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
RegrasView ..> App
class RegraGraduacaoController {
  +listar(request)$
  +salvar(d, request)$
}
class RegraGraduacaoService {
  +listar(c)$
  +salvar(c, d, u)$
}
App ..> RegraGraduacaoController : HTTP
RegraGraduacaoController ..> RegraGraduacaoService
class Rule
RegraGraduacaoController ..> Rule
```

```mermaid
sequenceDiagram
actor U as Gerente
participant A as App / View
participant C as RegraGraduacaoController
participant S as RegraGraduacaoService
participant DB as SQLite
U->>A: Executar ação
A->>C: PUT /api/rules
C->>DB: Consultar sessão e perfil
C->>S: salvar(c, d, u)
S->>S: Validar transição e mínimo positivo
alt Operação válida
 S->>DB: INSERT ou UPDATE rules; INSERT audit
 DB-->>S: Resultado
 S-->>C: ok
 C-->>A: JSON de sucesso
 A-->>U: Regra atualizada
else Erro de domínio ou autorização
 C-->>A: JSON de erro (4xx)
 A-->>U: Mensagem amigável
end
```

GET /api/rules lista as regras existentes.

## P.01 — Chamada

```mermaid
classDiagram
class ChamadaView {
  +render()
}
class App {
  +load(page)
  +pickLesson(id)
  +act(fn, message, refresh)
}
class LessonGroups {
  +render()
}
ChamadaView ..> LessonGroups
ChamadaView ..> App
class ChamadaController {
  +listar_aulas(request)$
  +abrir(id, request)$
  +confirmar(id, d, request)$
}
class ChamadaService {
  +listar_aulas(c, u)$
  +abrir(c, id, u)$
  +confirmar(c, id, d, u)$
}
App ..> ChamadaController : HTTP
ChamadaController ..> ChamadaService
class Attendance
ChamadaController ..> Attendance
```

```mermaid
sequenceDiagram
actor U as Professor
participant A as App / View
participant C as ChamadaController
participant S as ChamadaService
participant DB as SQLite
U->>A: Selecionar aula em andamento e marcar presentes
U->>A: Finalizar aula e confirmar
A->>C: PUT /api/lessons/{id}/attendance
C->>DB: Consultar sessão e perfil
C->>S: confirmar(c, id, d, u)
S->>S: Validar aula em andamento, não finalizada, professor e lista
alt Operação válida
 S->>DB: UPSERT attendance; UPDATE lessons; INSERT audit
 DB-->>S: Resultado
 S-->>C: presentes, ausentes, aptos
 C-->>A: JSON de sucesso
 A-->>U: Aula finalizada; chamada somente leitura
else Erro de domínio ou autorização
 C-->>A: JSON de erro (4xx)
 A-->>U: Mensagem amigável
end
```

GET /api/lessons/{id}/attendance invoca abrir e usa roster. O usuário marca os presentes antes de finalizar. O serviço usa lesson_phase para classificar as aulas e progress para calcular aptidão. O campo confirmed registra a finalização e impede novas gravações. Regra revisada pelo usuário: somente aulas em andamento podem receber chamada; P.01 PC-2 e UC.08 FA-2 do documento acadêmico anterior precisam ser atualizados.

## P.02 — Graduação

```mermaid
classDiagram
class GraduacoesView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
GraduacoesView ..> App
class GraduacaoController {
  +listar(request)$
  +conceder(d, request)$
}
class GraduacaoService {
  +listar(c, u)$
  +conceder(c, d, u)$
}
App ..> GraduacaoController : HTTP
GraduacaoController ..> GraduacaoService
class Graduation
GraduacaoController ..> Graduation
```

```mermaid
sequenceDiagram
actor U as Professor
participant A as App / View
participant C as GraduacaoController
participant S as GraduacaoService
participant DB as SQLite
U->>A: Executar ação
A->>C: POST /api/graduations
C->>DB: Consultar sessão e perfil
C->>S: conceder(c, d, u)
S->>S: Reavaliar matrícula, faixa, presenças e faturas; exigir justificativa na exceção
alt Operação válida
 S->>DB: INSERT graduations e vínculos de presença; UPDATE students; INSERT audit
 DB-->>S: Resultado
 S-->>C: belt e degree
 C-->>A: JSON de sucesso
 A-->>U: Graduação registrada; ciclo reiniciado
else Erro de domínio ou autorização
 C-->>A: JSON de erro (4xx)
 A-->>U: Mensagem amigável
end
```

GET /api/graduations retorna progresso e histórico. No fluxo excepcional os critérios regulares são dispensados; no normal são reavaliados. O cálculo do ciclo usa a data da última graduação.

## AD.01 — Configurar academia

```mermaid
classDiagram
class App {
  +extraPage()
}
class AcademiaController {
  +consultar()$
  +atualizar(d, request)$
}
class AcademiaService {
  +consultar(c)$
  +atualizar(c, d, u)$
}
App ..> AcademiaController : HTTP
AcademiaController ..> AcademiaService
class Academy
AcademiaController ..> Academy
```

```mermaid
sequenceDiagram
actor U as Administrador
participant A as App / View
participant C as AcademiaController
participant S as AcademiaService
participant DB as SQLite
U->>A: Executar ação
A->>C: PUT /api/academy
C->>DB: Consultar sessão e perfil
C->>S: atualizar(c, d, u)
S->>S: Validar nome, endereço e símbolo
alt Operação válida
 S->>DB: UPDATE academy; INSERT audit
 DB-->>S: Resultado
 S-->>C: ok
 C-->>A: JSON de sucesso
 A-->>U: Configuração salva
else Erro de domínio ou autorização
 C-->>A: JSON de erro (4xx)
 A-->>U: Mensagem amigável
end
```

GET /api/academy consulta configuração. Provedor de pagamento fixo como simulador.

## AL.01, AL.03 e AL.05 — Portal do aluno

```mermaid
classDiagram
class App {
  +extraPage()
}
class PortalAlunoController {
  +consultar(request)$
}
class PortalAlunoService {
  +consultar(c, u)$
}
App ..> PortalAlunoController : HTTP
PortalAlunoController ..> PortalAlunoService
```

```mermaid
sequenceDiagram
actor U as Aluno
participant A as App / View
participant C as PortalAlunoController
participant S as PortalAlunoService
participant DB as SQLite
U->>A: Executar ação
A->>C: GET /api/student/portal
C->>DB: Consultar sessão e perfil
C->>S: consultar(c, u)
S->>S: Obter progresso e dados do próprio usuário
alt Operação válida
 S->>DB: SELECT turmas, faturas, graduações, presenças, aulas e solicitações
 DB-->>S: Resultado
 S-->>C: DTO JSON de portal
 C-->>A: JSON de sucesso
 A-->>U: Progresso, turmas, histórico e mensalidades
else Erro de domínio ou autorização
 C-->>A: JSON de erro (4xx)
 A-->>U: Mensagem amigável
end
```

No React são abas separadas consumindo o mesmo endpoint. O ID é obtido da sessão.

## G.09 — Registrar pagamento manual

```mermaid
classDiagram
class App {
  +extraPage()
}
class PagamentoController {
  +listar_faturas(request)$
  +registrar_manual(id, d, request)$
  +simular(id, d, request)$
}
class PagamentoService {
  +listar_faturas(c)$
  +registrar_manual(c, id, d, u)$
  +simular(c, id, d, u)$
}
App ..> PagamentoController : HTTP
PagamentoController ..> PagamentoService
class Payment
PagamentoController ..> Payment
```

```mermaid
sequenceDiagram
actor U as Gerente
participant A as App / View
participant C as PagamentoController
participant S as PagamentoService
participant DB as SQLite
U->>A: Executar ação
A->>C: POST /api/finance/{id}/pay
C->>DB: Consultar sessão e perfil
C->>S: registrar_manual(c, id, d, u)
S->>S: pay(c, id, u, d, True): verificar fatura em aberto, forma e data
alt Operação válida
 S->>DB: INSERT payments; UPDATE invoices; INSERT audit
 DB-->>S: Resultado
 S-->>C: ok e status Paga
 C-->>A: JSON de sucesso
 A-->>U: Pagamento manual registrado
else Erro de domínio ou autorização
 C-->>A: JSON de erro (4xx)
 A-->>U: Mensagem amigável
end
```

GET /api/finance lista faturas. O serviço usa função auxiliar pay, não uma classe de gateway real.

## AL.02 — Consultar e pagar mensalidades (simulação)

```mermaid
classDiagram
class App {
  +extraPage()
}
class PagamentoController {
  +simular(id, d, request)$
}
class PagamentoService {
  +simular(c, id, d, u)$
}
App ..> PagamentoController : HTTP
PagamentoController ..> PagamentoService
class Payment
PagamentoController ..> Payment
```

```mermaid
sequenceDiagram
actor U as Aluno
participant A as App / View
participant C as PagamentoController
participant S as PagamentoService
participant DB as SQLite
U->>A: Executar ação
A->>C: POST /api/student/invoices/{id}/pay
C->>DB: Consultar sessão e perfil
C->>S: simular(c, id, d, u)
S->>S: pay(c, id, u, d, False): verificar titularidade, status e tentativa
alt Operação válida
 S->>DB: INSERT payment_attempts; em sucesso INSERT payments e UPDATE invoices
 DB-->>S: Resultado
 S-->>C: status e tentativa se falhar
 C-->>A: JSON de sucesso
 A-->>U: Paga ou Em confirmação
else Erro de domínio ou autorização
 C-->>A: JSON de erro (4xx)
 A-->>U: Mensagem amigável
end
```

A consulta de faturas usa PortalAlunoController. Cada tentativa é iniciada pela interface de demonstração. Não há PSP real nem scheduler. Após três falhas, G.09 permite regularizar manualmente.

## Demais classes da expansão

| US | Controller | Service | Rotas |
|---|---|---|---|
| G.01/G.02 | CadastroPessoaController | CadastroPessoaService | `/api/people/{kind}` |
| G.05 | GestaoTurmaController | GestaoTurmaService | `/api/manage/classes` |
| P.07/P.06 | AgendamentoController | AgendamentoService | `/api/professor/classes`, `POST /api/lessons` |
| G.07 | EncerramentoMatriculaController | EncerramentoMatriculaService | `DELETE /api/enrollments/{id}` |
| AL.04/G.11 | SolicitacaoController | SolicitacaoService | `/api/student/requests`, `/api/requests`, `/api/requests/{id}/decision` |

As classes acima ficam em `backend/extra.py`; para estender os diagramas, consulte os métodos e DTOs reais neste arquivo. Não é necessário que todo o modelo conceitual vire classes Python nesta prova de conceito. A prioridade da entrega é manter os diagramas de projeto das histórias escolhidas em consonância com o código apresentado.


## Extensão v3 — diagramas de projeto dos fluxos adicionais

Os componentes `FinalView` e `RecuperarView` estão em `frontend/final.js`. `FinalView.render()` seleciona a página; `App.load()` consulta e `App.act()` trata operações. Abaixo, os métodos reais das classes de Controller e Service; a autenticação e a transação são funções de `core.py`. A persistência é SQL via conexão SQLite, não uma entidade ORM.

### U.02 — Editar perfil

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class PerfilController {
  +consultar(request)$
  +atualizar(d, request)$
}
class PerfilService {
  +consultar(c, u)$
  +atualizar(c, u, d)$
}
App ..> PerfilController : HTTP
PerfilController ..> PerfilService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as PerfilController
participant S as PerfilService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: PUT /api/profile
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: atualizar(c,u,d)
S->>DB: Atualiza dados e invalida sessões se trocar senha
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### U.03 — Recuperar senha

```mermaid
classDiagram
class RecuperarView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
RecuperarView ..> App
class RecuperacaoController {
  +solicitar(d)$
  +redefinir(d)$
}
class RecuperacaoService {
  +solicitar(c, d)$
  +redefinir(c, d)$
}
App ..> RecuperacaoController : HTTP
RecuperacaoController ..> RecuperacaoService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as RecuperarView / App
participant C as RecuperacaoController
participant S as RecuperacaoService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/password/request
C->>S: solicitar(c,d)
S->>DB: Gera token, grava hash e envia SMTP ou caixa local
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### U.03 — Redefinir senha

```mermaid
classDiagram
class RecuperarView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
RecuperarView ..> App
class RecuperacaoController {
  +solicitar(d)$
  +redefinir(d)$
}
class RecuperacaoService {
  +solicitar(c, d)$
  +redefinir(c, d)$
}
App ..> RecuperacaoController : HTTP
RecuperacaoController ..> RecuperacaoService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as RecuperarView / App
participant C as RecuperacaoController
participant S as RecuperacaoService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/password/reset
C->>S: redefinir(c,d)
S->>DB: Valida token, atualiza senha, invalida sessão
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### AD.03 — Relatório geral

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class RelatorioController {
  +geral(request)$
  +inadimplencia(request)$
}
class RelatorioService {
  +inadimplencia(c)$
  +geral(c)$
}
App ..> RelatorioController : HTTP
RelatorioController ..> RelatorioService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as RelatorioController
participant S as RelatorioService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: GET /api/reports/overview
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: geral(c)
S->>DB: Agrega indicadores e faturamento
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### G.03 — Salvar estoque

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class EstoqueController {
  +consultar(request)$
  +criar(d, request)$
  +atualizar(id, d, request)$
  +vender(d, request)$
}
class EstoqueService {
  +consultar(c)$
  +salvar(c, d, u, id)$
  +vender(c, d, u)$
}
App ..> EstoqueController : HTTP
EstoqueController ..> EstoqueService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as EstoqueController
participant S as EstoqueService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/stock
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: salvar(c,d,u)
S->>DB: Insere item (salvar)
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### G.03 — Venda de kimono

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class EstoqueController {
  +consultar(request)$
  +criar(d, request)$
  +atualizar(id, d, request)$
  +vender(d, request)$
}
class EstoqueService {
  +consultar(c)$
  +salvar(c, d, u, id)$
  +vender(c, d, u)$
}
App ..> EstoqueController : HTTP
EstoqueController ..> EstoqueService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as EstoqueController
participant S as EstoqueService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/stock/sales
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: vender(c,d,u)
S->>DB: Baixa quantidade e registra venda
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### G.04 — Alterar salário

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class SalarioController {
  +listar(request)$
  +alterar(id, d, request)$
}
class SalarioService {
  +listar(c)$
  +alterar(c, id, d, u)$
}
App ..> SalarioController : HTTP
SalarioController ..> SalarioService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as SalarioController
participant S as SalarioService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: PUT /api/salaries/{id}
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: alterar(c,id,d,u)
S->>DB: Persiste salário e histórico
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### G.08 — Inadimplência

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class RelatorioController {
  +geral(request)$
  +inadimplencia(request)$
}
class RelatorioService {
  +inadimplencia(c)$
  +geral(c)$
}
App ..> RelatorioController : HTTP
RelatorioController ..> RelatorioService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as RelatorioController
participant S as RelatorioService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: GET /api/reports/overdue
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: inadimplencia(c)
S->>DB: Consulta faturas e calcula dias
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### P.03 — Alunos da turma

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class AcompanhamentoController {
  +listar(request)$
  +observacoes(request)$
  +registrar(d, request)$
}
class AcompanhamentoService {
  +listar(c, u)$
  +observacoes(c, u)$
  +registrar(c, d, u)$
}
App ..> AcompanhamentoController : HTTP
AcompanhamentoController ..> AcompanhamentoService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as AcompanhamentoController
participant S as AcompanhamentoService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: GET /api/professor/students
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: listar(c,u)
S->>DB: Consulta alunos autorizados e progress
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### P.04 — Observações

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class AcompanhamentoController {
  +listar(request)$
  +observacoes(request)$
  +registrar(d, request)$
}
class AcompanhamentoService {
  +listar(c, u)$
  +observacoes(c, u)$
  +registrar(c, d, u)$
}
App ..> AcompanhamentoController : HTTP
AcompanhamentoController ..> AcompanhamentoService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as AcompanhamentoController
participant S as AcompanhamentoService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/observations
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: registrar(c,d,u)
S->>DB: Valida professor e registra observação
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### P.05 — Cancelar aula

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class AlteracaoAulaController {
  +cancelar(id, d, request)$
  +remarcar(id, d, request)$
}
class AlteracaoAulaService {
  +validar(c, id, u)$
  +cancelar(c, id, d, u)$
  +remarcar(c, id, d, u)$
}
App ..> AlteracaoAulaController : HTTP
AlteracaoAulaController ..> AlteracaoAulaService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as AlteracaoAulaController
participant S as AlteracaoAulaService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/lessons/{id}/cancel
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: cancelar(c,id,d,u)
S->>DB: Verifica aula futura e grava motivo
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### P.05 — Remarcar aula

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class AlteracaoAulaController {
  +cancelar(id, d, request)$
  +remarcar(id, d, request)$
}
class AlteracaoAulaService {
  +validar(c, id, u)$
  +cancelar(c, id, d, u)$
  +remarcar(c, id, d, u)$
}
App ..> AlteracaoAulaController : HTTP
AlteracaoAulaController ..> AlteracaoAulaService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as AlteracaoAulaController
participant S as AlteracaoAulaService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/lessons/{id}/move
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: remarcar(c,id,d,u)
S->>DB: Verifica conflitos e atualiza horário
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### AL.06 — Encerrar vínculo

```mermaid
classDiagram
class FinalView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
FinalView ..> App
class CancelamentoVinculoController {
  +cancelar(d, request)$
}
class CancelamentoVinculoService {
  +cancelar(c, u)$
}
App ..> CancelamentoVinculoController : HTTP
CancelamentoVinculoController ..> CancelamentoVinculoService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as FinalView / App
participant C as CancelamentoVinculoController
participant S as CancelamentoVinculoService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/student/cancel
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: cancelar(c,u)
S->>DB: Encerra matrículas, inativa conta, conserva histórico
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### G.01/G.02 — Cadastro de pessoas

```mermaid
classDiagram
class App {
  +render()
}
class CadastroPessoaController {
  +listar(kind, request, q)$
  +criar(kind, d, request)$
  +atualizar(kind, sid, d, request)$
  +inativar(kind, sid, request)$
}
class CadastroPessoaService {
  +listar(c, kind, q)$
  +criar(c, kind, d, u)$
  +atualizar(c, kind, sid, d, u)$
  +inativar(c, kind, sid, u)$
}
App ..> CadastroPessoaController : HTTP
CadastroPessoaController ..> CadastroPessoaService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as App / App
participant C as CadastroPessoaController
participant S as CadastroPessoaService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/people/{kind}
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: criar(c,kind,d,u)
S->>DB: Cria usuário e perfil, fatura se aluno
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### G.05 — Cadastro de turma

```mermaid
classDiagram
class App {
  +render()
}
class GestaoTurmaController {
  +listar(request)$
  +criar(d, request)$
  +atualizar(id, d, request)$
  +inativar(id, request)$
}
class GestaoTurmaService {
  +listar(c)$
  +criar(c, d, u)$
  +atualizar(c, id, d, u)$
  +inativar(c, id, u)$
}
App ..> GestaoTurmaController : HTTP
GestaoTurmaController ..> GestaoTurmaService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as App / App
participant C as GestaoTurmaController
participant S as GestaoTurmaService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/manage/classes
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: criar(c,d,u)
S->>DB: Grava turma e horários
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### G.07 — Encerrar matrícula

```mermaid
classDiagram
class MatriculasView {
  +render()
}
class App {
  +load(page)
  +act(fn, message, refresh)
}
MatriculasView ..> App
class EncerramentoMatriculaController {
  +encerrar(id, request)$
}
class EncerramentoMatriculaService {
  +encerrar(c, id, u)$
}
App ..> EncerramentoMatriculaController : HTTP
EncerramentoMatriculaController ..> EncerramentoMatriculaService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as MatriculasView / App
participant C as EncerramentoMatriculaController
participant S as EncerramentoMatriculaService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: DELETE /api/enrollments/{id}
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: encerrar(c,id,u)
S->>DB: Inativa vínculo, preserva histórico
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### P.06/P.07 — Agendar aula

```mermaid
classDiagram
class App {
  +render()
}
class AgendamentoController {
  +listar_turmas(request)$
  +agendar(d, request)$
}
class AgendamentoService {
  +listar_turmas(c, u)$
  +agendar(c, d, u)$
}
App ..> AgendamentoController : HTTP
AgendamentoController ..> AgendamentoService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as App / App
participant C as AgendamentoController
participant S as AgendamentoService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/lessons
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: agendar(c,d,u)
S->>DB: Valida grade, horário e conflito
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### AL.04 — Solicitar matrícula

```mermaid
classDiagram
class App {
  +render()
}
class SolicitacaoController {
  +solicitar(d, request)$
  +listar(request)$
  +decidir(id, d, request)$
}
class SolicitacaoService {
  +solicitar(c, d, u)$
  +listar(c)$
  +decidir(c, id, d, u)$
}
App ..> SolicitacaoController : HTTP
SolicitacaoController ..> SolicitacaoService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as App / App
participant C as SolicitacaoController
participant S as SolicitacaoService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/student/requests
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: solicitar(c,d,u)
S->>DB: Valida vaga e cria pedido
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### G.11 — Decidir solicitação

```mermaid
classDiagram
class App {
  +render()
}
class SolicitacaoController {
  +solicitar(d, request)$
  +listar(request)$
  +decidir(id, d, request)$
}
class SolicitacaoService {
  +solicitar(c, d, u)$
  +listar(c)$
  +decidir(c, id, d, u)$
}
App ..> SolicitacaoController : HTTP
SolicitacaoController ..> SolicitacaoService
```

```mermaid
sequenceDiagram
actor U as Usuário
participant V as App / App
participant C as SolicitacaoController
participant S as SolicitacaoService
participant DB as SQLite
U->>V: Selecionar e confirmar operação
V->>C: POST /api/requests/{id}/decision
C->>DB: user(c, request, roles)
DB-->>C: usuário autorizado
C->>S: decidir(c,id,d,u)
S->>DB: Revalida vaga, cria matrícula e atualiza status
alt operação válida
 DB-->>S: resultado
 S-->>C: DTO / dict
 C-->>V: HTTP 2xx
 V-->>U: Mostra resultado
else falha
 S-->>C: erro de domínio ou persistência
 C-->>V: mensagem amigável
 V-->>U: feedback
end
```

### Rotina de mensalidade e retentativa (simulação)

`maintenance_loop()` chama `maintain()` periodicamente; `maintain()` abre `tx(True)`, cria faturas ausentes do mês corrente para alunos ativos, atualiza pendências vencidas e registra novas tentativas simuladas quando alcançam o prazo. Não é chamada pelo navegador.
