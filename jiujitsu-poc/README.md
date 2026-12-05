# Tatame v3 — POC acadêmica de Engenharia de Software 1

Protótipo local e de homologação remota do Sistema de Gerenciamento de Jiu-Jitsu da UFSCar. Backend Python/FastAPI, SQLite, frontend React em JavaScript (sem build obrigatório). Dados e credenciais são fictícios. Não é uma versão de produção.

## Executar localmente

Requer Python 3.11+ e acesso ao PyPI na primeira instalação. Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Abra http://127.0.0.1:8000 no navegador. API documentada em http://127.0.0.1:8000/docs. Para parar, Ctrl+C. Nas próximas execuções basta ativar a venv e executar o último comando. Não é necessário instalar Node.js: React é servido localmente (bibliotecas 16.0.x vendorizadas, apenas para a POC). No Windows, a ativação é `.venv\Scripts\activate`.

Alternativa com Docker: `docker compose up --build` e acesse a mesma URL. O Compose contém um serviço único para esta POC; SQLite é um arquivo, e o React é servido pelo backend. O banco fica persistido em volume. Não é necessário instalar um servidor de banco.

## Contas

Todas usam `Demo123!`:

| usuário | perfil |
|---|---|
| admin | Administrador |
| gerente | Gerente |
| professor | Professor |
| ana | Aluno |

Visitantes não precisam fazer login. A conta `ana` tem portal privado, progresso, faturas, turmas, histórico e solicitações. `bruno` possui uma fatura vencida. Todas as contas de exemplo usam a mesma senha.

## Roteiro sugerido para apresentação

1. Como visitante, abra Agenda: altere os filtros por dia e turma. Mostre uma aula cancelada, outra remarcada e uma extra. Abra Turmas: somente turmas ativas aparecem.
2. Entre como `admin`, abra Gerentes e crie um gerente fictício (ex.: nome João Demo, usuário `joaodemo`, e-mail `joao@example.test`, CPF `12345678900`, senha `Demo123!`, telefone `11999999999`, nascimento `1995-01-01`, admissão `2025-01-01`, salário 1500, turno Noite). Busque, edite e inative. Tente cadastrar os mesmos identificadores para mostrar o erro.
3. Saia e entre como `gerente`. Em Matrículas, matricule Elisa Rocha em Fundamentos; tente repetir. Em Regras de graduação, deixe Branca, grau 0, com 3 presenças. 
4. Saia e entre como `professor`. Em Chamada, escolha a aula extra de Fundamentos em andamento (em uma base nova, a aula extra é criada cinco minutos antes da inicialização; em uma base antiga, use o comando de demonstração abaixo). Marque Ana Ribeiro presente (ou use Marcar todos) e clique em Finalizar aula antes do fim do horário. Ana já tem duas presenças anteriores. 
5. Abra Graduações. Ana estará apta com três treinos e mensalidade em dia. Clique Graduar e confirme. Mostre novo grau, ciclo zerado e histórico. Bruno possui fatura em atraso; demonstre que a concessão normal está bloqueada e que a excepcional exige justificativa. Consulte a chamada finalizada: o backend bloqueia qualquer nova alteração.
6. Saia e tente login incorreto. Mostre mensagem genérica. Entre como aluno e demonstre o portal privado e a ausência de menus administrativos.

### Reiniciar os dados de demonstração

O banco é criado na primeira inicialização, com aulas relativas à data e hora daquele momento. Na véspera da apresentação, pare o servidor e execute `python reset_demo.py` para gerar a agenda da semana de apresentação e restaurar contas e dados. **O comando apaga todos os dados da POC, mediante confirmação.** Depois inicie novamente o servidor. No Docker, pare e remova o volume com `docker compose down -v` (apaga todos os dados da POC), depois suba novamente.

## Rastreabilidade

| História | Endpoint(s) |
|---|---|
| U.01 | POST /api/login, GET /api/me, POST /api/logout |
| V.01 | GET /api/public/agenda |
| V.02 | GET /api/public/classes |
| AD.02 | GET/POST /api/managers, PUT/DELETE /api/managers/{id} |
| G.06 | GET/POST /api/enrollments |
| G.10 | GET/PUT /api/rules |
| P.01 | GET /api/lessons, GET/PUT /api/lessons/{id}/attendance |
| P.02 | GET/POST /api/graduations |

## Testes

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Os testes criam um banco temporário e não modificam o banco de demonstração. `node --check frontend/app.js` é opcional para validar a sintaxe JavaScript.

## Limites e decisões

- Modo local sem TLS; modo remoto utiliza Caddy com HTTPS e autenticação externa. Não publicar diretamente a porta 8000; sem rate limiting dedicado ou endurecimento completo. Sessões expiráveis em cookies HttpOnly/SameSite, hash PBKDF2, controle de perfis no servidor, SQL parametrizado, transações e unicidade no banco.
- Flask/Django não estavam instalados no ambiente de criação, então a POC usa FastAPI. O React 16.0.x foi incluído para execução offline e sem npm; atualizar para React moderno na implementação definitiva. O projeto não utiliza JSX/Vite nesta POC.
- Seed inicial continua disponível; os cadastros de alunos, professores e turmas agora são editáveis. A POC utiliza faturas demonstrativas e gera a primeira fatura no cadastro, e possui manutenção mensal automática quando TATAME_MAINTENANCE=1. A regra de faixas adultas (Branca, Azul, Roxa, Marrom, Preta; quatro graus por faixa anterior à preta) é uma simplificação da demonstração, não uma regra oficial universal de graduação. A chamada finalizada fica somente para consulta, preservando a lista original. CPF valida formato e unicidade, não dígitos verificadores. Pagamentos e retentativas são simulados; não existe integração bancária nem processamento real de cartão; há manutenção periódica simulada.
- O backend passou pelos testes de integração. Foi feito smoke test das telas em Chromium com uma ponte para o TestClient (sem a navegação HTTP real, bloqueada neste ambiente). Docker Compose e Caddy da v3 ainda não foram executados neste ambiente.
- Arquitetura MVC adaptada: `frontend/app.js` (View React), `backend/main.py` (Controllers das histórias iniciais e DTOs), `backend/services.py` (Services e DAOs públicos), `backend/extra.py` (Controllers e Services da expansão), `backend/core.py` (autorização e transações), `backend/db.py` (persistência e seed). Ver `docs/DIAGRAMAS.md` para os diagramas de projeto sincronizados e as diferenças de abstração.

## Atualizar a v1 sem perder dados

1. Pare o Compose antigo (`docker compose down`, **sem** `-v`). Faça backup do volume ou da base SQLite.
2. Extraia o ZIP em outro diretório para comparar, ou copie os arquivos sobre a pasta antiga preservando `.git`, `data/` e o nome do projeto Compose.
3. Execute `docker compose up --build`. A rotina `upgrade()` adiciona tabelas e colunas à base antiga; não apaga cadastros.
4. Se quiser um estado de demonstração inteiramente novo, use `docker compose down -v` e `docker compose up --build` **somente** se puder perder todos os dados do volume.

## Expansão v2 — histórias de prioridade alta

| US | Funcionalidade | Endpoint |
|---|---|---|
| AD.01 | Identidade da academia | GET/PUT `/api/academy` |
| G.01 | Professores | GET/POST/PUT/DELETE `/api/people/professors` |
| G.02 | Alunos e plano inicial | GET/POST/PUT/DELETE `/api/people/students` |
| G.05 | Turmas e grade | GET/POST/PUT/DELETE `/api/manage/classes` |
| P.07 | Agendar aula regular | POST `/api/lessons` |
| AL.01 | Progresso | GET `/api/student/portal` |
| AL.02 | Faturas e pagamento simulado | GET `/api/student/portal`, POST `/api/student/invoices/{id}/pay` |
| AL.03, AL.05 | Turmas e histórico | GET `/api/student/portal` |
| AL.04, G.11 | Solicitação e decisão | POST `/api/student/requests`, GET `/api/requests`, POST `/api/requests/{id}/decision` |
| G.09 | Pagamento manual | GET `/api/finance`, POST `/api/finance/{id}/pay` |
| G.07 | Encerrar matrícula | DELETE `/api/enrollments/{id}` |
| P.06 | Agendar aula extra | POST `/api/lessons` |

As rotas PUT/DELETE dos cadastros recebem `/{id}`. O logo é representado por um símbolo textual de até 12 caracteres; não há upload de arquivo. O provedor é fixo como simulador local. A POC preserva registros por inativação. Faixas adultas simplificadas e vencimentos de 1 a 28. Professor de turma com aula histórica não pode ser substituído neste protótipo.

### Demo integrada adicional

- Aluno `ana`: progresso, turmas e histórico. Pague a fatura pendente com PIX em modo simulado. Alternativamente escolha falha técnica três vezes, usando Simular nova tentativa para acelerar o intervalo real; a terceira falha orienta a procurar a gerência. Não informe dados bancários.
- Aluno `ana`: em Minhas turmas, solicite vaga no Treino avançado. Como `gerente`, aprove ou recuse em Solicitações. Volte à conta da Ana e confirme o resultado.
- Aluno `bruno`: confira o atraso; como aluno, simule o pagamento ou registre manualmente como gerente. A situação financeira reflete-se na aptidão do professor.
- Como gerente: cadastre novo professor/aluno/turma e matricule; como professor, escolha uma data futura que corresponda à grade da sua turma e agende a aula. A aula aparece na agenda da semana correspondente.

## Entrega da Sprint 4

- Código único no repositório e stack única. O professor sugeriu Flask, mas a escolha de FastAPI é válida pelo enunciado e preserva a versão já testada pela equipe.
- `docs/DIAGRAMAS.md`: Mermaid editável com os diagramas de projeto das histórias originais e de algumas histórias adicionadas. Copie/reconstrua os diagramas escolhidos no GDocs, confira o PDF final e ajuste os diagramas restantes antes do envio.
- Um integrante publica o repositório no GitHub e disponibiliza o link público do GDocs e da apresentação. Este pacote não publica automaticamente nenhum link. Não comite o banco, `.env`, `.venv` nem credenciais reais.

## Usabilidade e acessibilidade

A interface utiliza navegação por perfil, indicação de página atual, rótulos de campos, contraste de foco, link de salto ao conteúdo, botões com alvos mínimos de 44 px, textos de status (não dependem apenas de cor), carregamento e mensagens de erro/sucesso, confirmações para operações sensíveis e layout adaptável a dispositivos móveis. Essas escolhas atendem princípios de visibilidade do estado, prevenção de erros, controle do usuário e consistência. Não constituem certificação WCAG; falta auditoria manual completa com leitores de tela e usuários reais.


## Versão 3 — deploy remoto e cobertura final

**Deploy:** siga [docs/DEPLOY-MAGALU.md](docs/DEPLOY-MAGALU.md). Use o arquivo `compose.remote.yaml` isoladamente (não combine com o Compose local, que publica a porta local do backend). O script `scripts/setup-remote.sh` gera credenciais distintas para a proteção externa e o sistema. Não envie `.env.remote` ao repositório. Para preservar o banco v2 local ao migrar para a imagem não-root, após parar o container antigo rode `docker compose run --rm --no-deps --user root app chown -R 10001:10001 /app/data`, depois `docker compose up --build`. Faça backup antes. Não é necessário com volume novo.

### Dados adicionais

`TATAME_SEED_MORE=1` (já configurado nos dois arquivos Compose) amplia o seed apenas uma vez e mantém os casos da v1/v2: 41 alunos, quatro professores, nove turmas (oito ativas), 63 aulas, 40 matrículas ativas inicialmente, dezenas de faturas e centenas de registros de chamada, estoque, vendas, graduações excepcionais de exemplo e observações. Quantidades de presenças e faturas variam com a data e uso. As contas `sensei1` a `sensei3` e `aluno01` a `aluno36` também usam a senha de demonstração do ambiente. Sem Docker, execute `TATAME_SEED_MORE=1 TATAME_MAINTENANCE=1 python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`. Não habilite seed em banco com dados reais.

### Novas histórias

| US | Endpoint(s) |
|---|---|
| AD.03 | GET `/api/reports/overview` |
| U.02 | GET/PUT `/api/profile` |
| U.03 | POST `/api/password/request`, POST `/api/password/reset` |
| G.03 | GET/POST `/api/stock`, PUT `/api/stock/{id}`, POST `/api/stock/sales` |
| G.04 | GET `/api/salaries`, PUT `/api/salaries/{id}` |
| G.08 | GET `/api/reports/overdue` |
| P.03 | GET `/api/professor/students` |
| P.04 | GET/POST `/api/observations` |
| P.05 | POST `/api/lessons/{id}/cancel`, `/move` |
| AL.06 | POST `/api/student/cancel` |

A manutenção, habilitada nos Compose, roda a cada minuto: cria a fatura do mês corrente para alunos ativos sem duplicar, atualiza pendentes vencidas, e reproduz a segunda e terceira falhas simuladas após 2 minutos e 1 dia. A simulação manual continua disponível para acelerar a apresentação. Não retroage para gerar meses perdidos durante uma interrupção. Avisos aparecem como situação da fatura (terceira falha) e no log; sem notificações externas de pagamentos. A recuperação usa SMTP configurável ou caixa de demonstração acessível apenas ao operador (`python -m scripts.mailbox`).

### Testes e escopo

Ver [docs/COBERTURA.md](docs/COBERTURA.md), [docs/DIAGRAMAS.md](docs/DIAGRAMAS.md), [docs/DEPLOY-MAGALU.md](docs/DEPLOY-MAGALU.md) e [docs/DESIGN.md](docs/DESIGN.md). A POC contempla as 32 US e os 12 UC do documento final, mas alguns requisitos são aproximações demonstrativas: pagamento sem provedor real, recuperação por caixa local se SMTP não configurado, logo textual, exclusão por inativação, faixas simplificadas, ausência de envio externo dos avisos financeiros. Ainda não é uma implementação integral de produção nem uma validação de todos os fluxos UML originais. As telas da v3 não receberam teste executável de navegador e Docker/TLS dependem da VM; os testes automatizados Python exercitam os principais caminhos. Não substitua o GDocs sem revisar os diagramas de projeto com a equipe.


## v3.1 — menu lateral e novo fluxo de chamada

- Menu por perfil, recolhível no desktop e gaveta no celular. O estado recolhido é salvo no navegador. Os códigos de requisitos aparecem somente na documentação.
- Aulas em andamento, próximas e passadas. O servidor calcula a fase no fuso America/Sao_Paulo: início inclusivo, término exclusivo, e confirmação encerra imediatamente. Canceladas não permitem chamada. Aulas que expiram sem chamada ficam somente para consulta de status.
- A presença é selecionada na tela e persistida atomicamente ao clicar em **Finalizar aula**. Não há rascunho persistente; finalize antes do horário de término. Não são permitidas correções após finalizar, mesmo antes do término previsto.
- **Divergência deliberada:** P.01 PC-2 e UC.08 FA-2 do documento acadêmico anterior admitiam aulas finalizadas e correção; atualize requisitos e diagramas compartilhados para refletir a nova regra. As tabelas anteriores são preservadas; `lessons.confirmed` representa a finalização.
- Para criar uma aula extra de demonstração em andamento (sem alterar aulas anteriores, apenas com dados fictícios), execute depois de subir a aplicação:

```sh
docker compose exec app python -m scripts.demo_live
```

Na VM: `docker compose --env-file .env.remote -f compose.remote.yaml exec app python -m scripts.demo_live`. Se houver uma aula em andamento para o professor de Fundamentos, o comando retorna essa aula; se houver conflito com uma aula futura, não cria outra.

- Os dois arquivos Compose têm `volume-init`, serviço de execução única que ajusta permissões do volume legado para UID/GID 10001 antes de iniciar o app não root. A saída normal desse serviço é código 0. Não use `down -v` para atualizar uma base existente.

## Correção v3.1.1

Corrige a tela em branco causada pelo uso de `React.Fragment`, indisponível no React 16.0.0 incluído localmente. Substitui os quatro usos por agrupamentos HTML com `display: contents`, sem alteração no banco ou na API. Para atualizar, substitua `frontend/app.js` e `frontend/styles.css` e reconstrua o container.
