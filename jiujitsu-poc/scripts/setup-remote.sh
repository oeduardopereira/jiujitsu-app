#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
if [[ -e .env.remote ]]; then echo '.env.remote já existe; não será sobrescrito.' >&2; exit 1; fi
read -rp 'Domínio público (ex.: tatame.seudominio.com): ' domain
[[ "$domain" =~ ^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,}$ ]] || { echo 'Domínio inválido.' >&2; exit 1; }
gate=$(openssl rand -hex 18)
demo=$(openssl rand -hex 18)
hash=$(docker run --rm caddy:2-alpine caddy hash-password --plaintext "$gate")
printf "TATAME_DOMAIN=%s\nDEMO_PASSWORD=%s\nGATE_HASH='%s'\n" "$domain" "$demo" "$hash" > .env.remote
printf 'Guarde estas credenciais em local seguro.\nProteção externa: equipe / %s\nContas Tatame: admin, gerente, professor, ana, bruno, sensei1, aluno01... / %s\n' "$gate" "$demo"
