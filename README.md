# Tatame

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
