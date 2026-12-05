# Tatame v3 — publicação em VM Magalu Cloud

Ambiente acadêmico de homologação, exclusivamente com dados fictícios. Não é produto pronto para dados reais. Use uma VM dedicada Linux (Ubuntu 24.04 LTS, por exemplo); 1–2 vCPU, 2 GB RAM e 15–20 GB de disco são uma sugestão inicial, não requisito medido. Sem PostgreSQL, Kubernetes ou balanceador. Caddy termina TLS e encaminha para FastAPI; SQLite está dentro do volume persistente. Apenas Caddy publica portas na VM.

## 1. Rede, IP e DNS

No console Magalu Cloud, confirme que a VM está em uma VPC, tem IPv4 público associado e grupo de segurança adequado. Para acesso com domínio público, configure regra de entrada TCP 22 apenas do IP de administração (/32), TCP 80 e 443 da internet (necessários para acesso e emissão/renovação automática de certificado), e saída para a internet. Não abra 8000. Revise todas as regras e grupos associados, inclusive IPv6 se habilitado. Se preferir acesso só por túnel SSH, basta 22 do IP autorizado (ver final).

Crie um registro DNS A de `tatame.seudominio.com` apontando para o IPv4 público. Não crie AAAA se IPv6 não estiver configurado. Aguarde o DNS resolver corretamente. O script exige um domínio real controlado por você; não pressupõe compra de domínio nem inventa IP.

Referências oficiais: https://docs.magalu.cloud/docs/security/deploy/ ; https://docs.magalu.cloud/docs/network/how-to/create-security-groups/ ; https://docs.magalu.cloud/docs/computing/virtual-machine/how-to/create-instances/create-instance .

## 2. Preparar a VM

Conecte por chave SSH (`ssh USUARIO@IP_PUBLICO`, nome depende da imagem). Instale Docker Engine e plugin Compose pela documentação oficial da distribuição: https://docs.docker.com/engine/install/ubuntu/ . Evite instalar o Docker via scripts não inspecionados. Verifique `docker version`, `docker compose version`; instale `openssl`, `unzip` e `python3`. Configure permissões para executar Docker com seu usuário (ou use `sudo` consistentemente; acesso ao Docker equivale a privilégios administrativos). Ative o serviço Docker.

Do computador local, copie o ZIP: `scp jiujitsu-poc-v3.zip USUARIO@IP_PUBLICO:~/`. Na VM:

```sh
mkdir -p ~/tatame
unzip ~/jiujitsu-poc-v3.zip -d ~/tatame
cd ~/tatame/jiujitsu-poc
bash scripts/setup-remote.sh
```

Guarde as duas senhas geradas: a primeira protege a POC inteira via HTTP Basic (usuário `equipe`); a segunda é a senha inicial das contas Tatame. O arquivo `.env.remote` tem permissões restritas e não deve ser publicado. O script não sobrescreve configuração existente. Para alterar senha externa, gere novo hash com `docker run --rm caddy:2-alpine caddy hash-password` (interativo) e atualize `GATE_HASH` entre aspas simples; reinicie Caddy. A senha interna inicial é aplicada uma vez ao banco de demonstração; mudanças posteriores são feitas pelo perfil/reset. O banco remoto deve ser exclusivamente fictício: na primeira inicialização remota, o bootstrap substitui as senhas existentes por uma senha compartilhada de demonstração.

## 3. Subir e validar

```sh
docker compose --env-file .env.remote -f compose.remote.yaml config --quiet
docker compose --env-file .env.remote -f compose.remote.yaml up -d --build
docker compose --env-file .env.remote -f compose.remote.yaml ps
docker compose --env-file .env.remote -f compose.remote.yaml logs --tail=100 app caddy
```

Acesse `https://SEU_DOMINIO` em outro computador. Digite o usuário `equipe` e a senha externa. Depois, use a conta Tatame desejada (admin, gerente, professor, ana, bruno, sensei1, aluno01 etc.) e a senha interna gerada. A agenda continua pública **dentro da POC protegida**, sem login Tatame; o portão externo é intencional para não disponibilizar operações acadêmicas livremente na Internet. O navegador deve indicar HTTPS válido; teste em janela anônima. Sem credencial externa, espere HTTP 401. Com a credencial externa, `/api/health` deve responder `{"status":"ok"}`. Não use `curl -k` como validação TLS.

## 4. Operação

Comandos abaixo sempre na raiz do projeto da VM. Para simplificar, use `alias tc='docker compose --env-file .env.remote -f compose.remote.yaml'` em seu shell, depois `tc ps`, `tc logs -f`, `tc up -d --build`, `tc down` (preserva volumes). Não use `down -v` em atualização. Uma única instância do app e um único worker são intencionais (SQLite e scheduler). Não escale réplicas com o mesmo arquivo SQLite. O Compose usa restart unless-stopped e healthcheck. Os arquivos de Caddy persistem certificados; o volume demo_data persiste o banco. HTTPS depende de DNS, acesso externo às portas e configuração real da VM.

Backup: `bash scripts/backup.sh` faz snapshot consistente via SQLite backup API e valida integridade. Copie o arquivo para outro host seguro; snapshots da VM são complementares. Restauração: `bash scripts/restore.sh backups/ARQUIVO.sqlite3` (confirmação e parada do app). Faça backup antes de atualizar ou restaurar. Não misture backups de contas/ambientes diferentes. Mantenha o mesmo nome de projeto Compose para reutilizar o volume. Automatize backup com cron de usuário autorizado, por exemplo diariamente, e monitore espaço. O backup contém dados privados e senhas com hash; nunca publique no GitHub.

Recuperação de senha: se quiser e-mail real, configure SMTP_HOST, SMTP_PORT, SMTP_FROM, SMTP_USER, SMTP_PASSWORD no `.env.remote`, usando um SMTP autorizado com STARTTLS. Os endereços seed terminam em example.test e não recebem mensagens. No modo simulado (padrão), após solicitar recuperação, o operador consulta `tc exec -T app python -m scripts.mailbox` e entrega o código somente ao participante autorizado. O código expira em 20 minutos e é de uso único.

## 5. Sem domínio: túnel SSH

Alternativa de demonstração restrita, não um site público: use `docker compose up -d --build` na VM (porta 8000 vinculada a 127.0.0.1). Em cada cliente autorizado: `ssh -N -L 8000:127.0.0.1:8000 USUARIO@IP_PUBLICO`, depois `http://127.0.0.1:8000`. O túnel cifra o tráfego entre cliente e VM, mas o navegador usa HTTP local e as credenciais de demonstração são as locais. Não abra 8000 no grupo de segurança. Esta alternativa não usa Caddy.

## 6. Limites

Deploy não executado na Magalu Cloud: sem acesso à VM, IP/DNS/chave e Docker Engine neste ambiente. O pacote é configuração de homologação, não atestado de segurança. Docker Compose, Caddy/TLS, SMTP e backup/restore precisam de smoke test real na VM. Dados fictícios, pagamento simulado, frontend React 16 legado, sem MFA/rate limiter dedicado, sem avaliação de segurança completa. Não use para operação real ou dados de menores até revisar segurança/LGPD, atualizar dependências e usar um provedor de pagamento real.
