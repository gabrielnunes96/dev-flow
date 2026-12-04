#!/usr/bin/env bash
# Deploy declarativo de banco — o MESMO passo no PR (banco temporário pr_*) e no deploy de cada ambiente.
# Ordem: [guard → backup, só no deploy] → pre-deploy/ → schema (relatório, bloqueio de perda, aplicação)
#        → seeds/ → pos-deploy/ → convergência (novo diff tem que sair vazio).
#
# Variáveis (ambiente; senhas nunca em argumento de log):
#   MOTOR=sqlserver|postgres   MODO=prova|deploy
#   DB_HOST DB_PORTA DB_BANCO DB_USUARIO DB_SENHA
#   PASTA      raiz do banco no repositório (pre-deploy/, seeds/, pos-deploy/)
#   ARTEFATO   .dacpac (sqlserver) ou main.sql gerado por montar_schema_pg.py (postgres)
#   SAIDA      pasta dos relatórios (padrão: ./out/relatorio)
#   LIBERAR_PERDA=true  só com aprovação registrada (parâmetro da pipeline); padrão false
#   AMBIENTE   marcador esperado na tabela __Environment (obrigatório no deploy)
#   BACKUP_DIR pasta do backup (sqlserver: no servidor; postgres: no agente). SEM_BACKUP=true pula, de propósito.
#   sqlserver: DB_CONFIAR_CERTIFICADO=true para TrustServerCertificate (só em desenvolvimento)
#   postgres:  SCHEMA_PG (padrão public), PG_SSLMODE (padrão prefer), LOCK_TIMEOUT (padrão 30s),
#              PLANO_HOST PLANO_PORTA PLANO_BANCO PLANO_USUARIO PLANO_SENHA (banco auxiliar do pgschema;
#              padrão: o mesmo servidor e login; PLANO_BANCO obrigatório)
# Saída: 0 ok; 2 configuração; 3 perda de dados bloqueada; 4 não convergiu; outro = falha da ferramenta.
set -euo pipefail
shopt -s nullglob

ESTEIRA="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
SAIDA="${SAIDA:-./out/relatorio}"
LIBERAR_PERDA="${LIBERAR_PERDA:-false}"; LIBERAR_PERDA="${LIBERAR_PERDA,,}"  # parâmetro booleano do CI chega como True/False

falha() { echo "aplicar: $1" >&2; exit "${2:-2}"; }
exigir() { for v in "$@"; do [ -n "${!v:-}" ] || falha "variável $v obrigatória"; done; }

exigir MOTOR MODO DB_HOST DB_PORTA DB_BANCO DB_USUARIO DB_SENHA PASTA ARTEFATO
case "$MOTOR" in sqlserver|postgres) ;; *) falha "MOTOR deve ser sqlserver ou postgres";; esac
case "$MODO" in prova|deploy) ;; *) falha "MODO deve ser prova ou deploy";; esac
case "$LIBERAR_PERDA" in true|false) ;; *) falha "LIBERAR_PERDA deve ser true ou false";; esac
[ -f "$ARTEFATO" ] || falha "artefato não encontrado: $ARTEFATO"
if [ "$MODO" = deploy ]; then
  exigir AMBIENTE
  [ -n "${BACKUP_DIR:-}" ] || [ "${SEM_BACKUP:-false}" = true ] || falha "deploy sem BACKUP_DIR (use SEM_BACKUP=true só se o backup for garantido de outro jeito)"
fi
case "$DB_BANCO" in pr_*) [ "$MODO" = prova ] || falha "deploy de ambiente não aponta para banco pr_*";; *) [ "$MODO" = deploy ] || falha "MODO=prova só em banco temporário pr_*";; esac
mkdir -p "$SAIDA"

# ---------- conexão por motor ----------
if [ "$MOTOR" = sqlserver ]; then
  CERT=(); [ "${DB_CONFIAR_CERTIFICADO:-false}" = true ] && CERT=(-C)
  export SQLCMDPASSWORD="$DB_SENHA"
  sql_arquivo() { sqlcmd -b -I "${CERT[@]}" -S "$DB_HOST,$DB_PORTA" -d "$DB_BANCO" -U "$DB_USUARIO" -i "$1"; }
  sql_texto()   { sqlcmd -b -I "${CERT[@]}" -S "$DB_HOST,$DB_PORTA" -d "$DB_BANCO" -U "$DB_USUARIO" -Q "$1"; }
  ALVO_SP=(/TargetServerName:"$DB_HOST,$DB_PORTA" /TargetDatabaseName:"$DB_BANCO" /TargetUser:"$DB_USUARIO"
           /TargetPassword:"$DB_SENHA" /TargetTrustServerCertificate:"${DB_CONFIAR_CERTIFICADO:-false}")
  bloquear=True; [ "$LIBERAR_PERDA" = true ] && bloquear=False
  PARAMS_SP=(/p:BlockOnPossibleDataLoss="$bloquear" /p:DropObjectsNotInSource=True
             "/p:DoNotDropObjectTypes=Users;Logins;RoleMembership;Permissions;Credentials;DatabaseScopedCredentials;ApplicationRoles;DatabaseRoles"
             /p:CreateNewDatabase=False /p:IncludeTransactionalScripts=True /p:ScriptDatabaseOptions=False)
else
  export PGHOST="$DB_HOST" PGPORT="$DB_PORTA" PGDATABASE="$DB_BANCO" PGUSER="$DB_USUARIO" PGPASSWORD="$DB_SENHA"
  export PGSSLMODE="${PG_SSLMODE:-prefer}"
  SCHEMA_PG="${SCHEMA_PG:-public}"
  exigir PLANO_BANCO
  export PGSCHEMA_PLAN_HOST="${PLANO_HOST:-$DB_HOST}" PGSCHEMA_PLAN_PORT="${PLANO_PORTA:-$DB_PORTA}"
  export PGSCHEMA_PLAN_DB="$PLANO_BANCO" PGSCHEMA_PLAN_USER="${PLANO_USUARIO:-$DB_USUARIO}"
  export PGSCHEMA_PLAN_PASSWORD="${PLANO_SENHA:-$DB_SENHA}" PGSCHEMA_PLAN_SSLMODE="$PGSSLMODE"
  sql_arquivo() { psql -X -q -v ON_ERROR_STOP=1 -f "$1"; }
  sql_texto()   { psql -X -q -v ON_ERROR_STOP=1 -c "$1"; }
fi

rodar_pasta() {
  local dir="$PASTA/$1" f
  [ -d "$dir" ] || return 0
  for f in $(find "$dir" -maxdepth 1 -name '*.sql' | LC_ALL=C sort); do
    echo "aplicar: $1/$(basename "$f")"
    sql_arquivo "$f"
  done
}

resumo() {  # resumo <relatório> <título> [opções do resumir_diff]
  local rel="$1" tit="$2"; shift 2
  "$PYTHON" -I "$ESTEIRA/resumir_diff.py" --motor "$MOTOR" --relatorio "$rel" --banco "${BANCO_ROTULO:-$DB_BANCO}" --titulo "$tit" "$@"
}

diff_schema() {  # diff_schema <prefixo> → relatório em $SAIDA/<prefixo>.xml|json
  if [ "$MOTOR" = sqlserver ]; then
    sqlpackage /Action:DeployReport /SourceFile:"$ARTEFATO" "${ALVO_SP[@]}" "${PARAMS_SP[@]}" /OutputPath:"$SAIDA/$1.xml" /Quiet:True >/dev/null
    echo "$SAIDA/$1.xml"
  else
    pgschema plan --db "$DB_BANCO" --user "$DB_USUARIO" --host "$DB_HOST" --port "$DB_PORTA" --schema "$SCHEMA_PG" \
      --file "$ARTEFATO" --no-color --output-json "$SAIDA/$1.json" --output-human "$SAIDA/$1.txt" >/dev/null
    echo "$SAIDA/$1.json"
  fi
}

# ---------- 1. guard e backup (só no deploy de ambiente) ----------
if [ "$MODO" = deploy ]; then
  echo "aplicar: guard de ambiente ($DB_BANCO / $AMBIENTE)"
  case "$AMBIENTE$DB_BANCO" in *"'"*|*"]"*|*'"'*) falha "AMBIENTE/DB_BANCO com caractere inválido";; esac
  if [ "$MOTOR" = sqlserver ]; then
    sql_texto "IF DB_NAME() <> N'$DB_BANCO' THROW 50001, N'Guard: DB_NAME() diferente do esperado.', 1;
IF OBJECT_ID(N'dbo.__Environment') IS NULL THROW 50002, N'Guard: tabela dbo.__Environment ausente no alvo.', 1;
IF NOT EXISTS (SELECT 1 FROM dbo.__Environment WHERE Ambiente = N'$AMBIENTE') THROW 50003, N'Guard: marcador de ambiente diferente do esperado.', 1;" \
      || falha "guard de ambiente recusou o alvo" 5
  else
    sql_texto "DO \$\$ BEGIN
  IF current_database() <> '$DB_BANCO' THEN RAISE EXCEPTION 'Guard: current_database() diferente do esperado.'; END IF;
  IF to_regclass('public.__environment') IS NULL THEN RAISE EXCEPTION 'Guard: tabela public.__environment ausente no alvo.'; END IF;
  IF NOT EXISTS (SELECT 1 FROM public.__environment WHERE ambiente = '$AMBIENTE') THEN RAISE EXCEPTION 'Guard: marcador de ambiente diferente do esperado.'; END IF;
END \$\$;" || falha "guard de ambiente recusou o alvo" 5
  fi
  if [ "${SEM_BACKUP:-false}" != true ]; then
    carimbo="$(date -u +%Y%m%dT%H%M%SZ)"
    echo "aplicar: backup em $BACKUP_DIR"
    if [ "$MOTOR" = sqlserver ]; then
      sql_texto "BACKUP DATABASE [$DB_BANCO] TO DISK = N'$BACKUP_DIR/${DB_BANCO}_$carimbo.bak' WITH COPY_ONLY, CHECKSUM, INIT;"
    else
      mkdir -p "$BACKUP_DIR"
      pg_dump -Fc -f "$BACKUP_DIR/${DB_BANCO}_$carimbo.dump"
    fi
  fi
fi

# ---------- 2. pré-deploy (scripts de única vez, idempotentes) ----------
rodar_pasta pre-deploy

# ---------- 3. schema declarativo ----------
bloquear_opt=(); [ "$MODO" = deploy ] && [ "$LIBERAR_PERDA" = false ] && bloquear_opt=(--bloquear-perda)
relatorio="$(diff_schema relatorio)"
set +e
resumo "$relatorio" "Prévia do deploy" --saida "$SAIDA/resumo.md" "${bloquear_opt[@]}"
rc=$?
set -e
[ "$rc" -eq 3 ] && falha "perda de dados possível; libere com aprovação (LIBERAR_PERDA=true) ou trate no pré-deploy" 3
[ "$rc" -eq 0 ] || exit "$rc"

echo "aplicar: aplicando schema"
if [ "$MOTOR" = sqlserver ]; then
  sqlpackage /Action:Publish /SourceFile:"$ARTEFATO" "${ALVO_SP[@]}" "${PARAMS_SP[@]}"
else
  pgschema apply --db "$DB_BANCO" --user "$DB_USUARIO" --host "$DB_HOST" --port "$DB_PORTA" --schema "$SCHEMA_PG" \
    --plan "$relatorio" --auto-approve --no-color --lock-timeout "${LOCK_TIMEOUT:-30s}"
fi

# ---------- 4. seeds idempotentes e pós-deploy ----------
rodar_pasta seeds
rodar_pasta pos-deploy

# ---------- 5. convergência: o banco ficou igual ao Git ----------
convergencia="$(diff_schema convergencia)"
set +e
resumo "$convergencia" "Convergência" --saida "$SAIDA/convergencia.md" --exigir-vazio >/dev/null
rc=$?
set -e
[ "$rc" -eq 0 ] || falha "o schema aplicado não convergiu com o Git (veja $SAIDA/convergencia.md)" 4
echo "aplicar: ok — schema igual ao Git ($MOTOR, $DB_BANCO)"
