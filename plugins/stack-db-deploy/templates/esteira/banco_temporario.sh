#!/usr/bin/env bash
# Banco temporário do PR: cria com o schema do alvo (sem dados) ou dropa. Só aceita nome pr_*.
#   banco_temporario.sh criar  pr_<PR>_<banco>_<build>
#   banco_temporario.sh dropar pr_<PR>_<banco>_<build>
# Variáveis:
#   MOTOR=sqlserver|postgres
#   VAL_HOST VAL_PORTA VAL_USUARIO VAL_SENHA        servidor de validação (login que só cria/dropa o que criou)
#   ALVO_HOST ALVO_PORTA ALVO_BANCO ALVO_USUARIO ALVO_SENHA   alvo, com login SÓ de leitura (criar)
#   SAIDA (padrão ./out/relatorio)  CONFIAR_CERTIFICADO=true (sqlserver, só desenvolvimento)
#   postgres: SCHEMA_PG (padrão public), PG_SSLMODE (padrão prefer). Cria também <nome>_plano (banco auxiliar do pgschema).
# Saída: 0 ok, 2 configuração ou nome recusado, outro = falha da ferramenta.
set -euo pipefail

falha() { echo "banco_temporario: $1" >&2; exit "${2:-2}"; }
exigir() { for v in "$@"; do [ -n "${!v:-}" ] || falha "variável $v obrigatória"; done; }

acao="${1:-}"; nome="${2:-}"
case "$acao" in criar|dropar) ;; *) falha "uso: banco_temporario.sh criar|dropar pr_<nome>";; esac
[[ "$nome" =~ ^pr_[a-z0-9_]{1,100}$ ]] || falha "nome recusado: '$nome' (só pr_ seguido de minúsculas, dígitos e _)"
exigir MOTOR VAL_HOST VAL_PORTA VAL_USUARIO VAL_SENHA
SAIDA="${SAIDA:-./out/relatorio}"; mkdir -p "$SAIDA"

if [ "$MOTOR" = sqlserver ]; then
  CERT=(); [ "${CONFIAR_CERTIFICADO:-false}" = true ] && CERT=(-C)
  export SQLCMDPASSWORD="$VAL_SENHA"
  if [ "$acao" = dropar ]; then
    sqlcmd -b -I "${CERT[@]}" -S "$VAL_HOST,$VAL_PORTA" -d master -U "$VAL_USUARIO" -Q "IF DB_ID(N'$nome') IS NOT NULL
BEGIN ALTER DATABASE [$nome] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [$nome]; END"
  else
    exigir ALVO_HOST ALVO_PORTA ALVO_BANCO ALVO_USUARIO ALVO_SENHA
    sqlpackage /Action:Extract /SourceServerName:"$ALVO_HOST,$ALVO_PORTA" /SourceDatabaseName:"$ALVO_BANCO" \
      /SourceUser:"$ALVO_USUARIO" /SourcePassword:"$ALVO_SENHA" /SourceTrustServerCertificate:"${CONFIAR_CERTIFICADO:-false}" \
      /TargetFile:"$SAIDA/alvo.dacpac" /p:ExtractAllTableData=False /p:VerifyExtraction=False /Quiet:True
    sqlpackage /Action:Publish /SourceFile:"$SAIDA/alvo.dacpac" /TargetServerName:"$VAL_HOST,$VAL_PORTA" \
      /TargetDatabaseName:"$nome" /TargetUser:"$VAL_USUARIO" /TargetPassword:"$VAL_SENHA" \
      /TargetTrustServerCertificate:"${CONFIAR_CERTIFICADO:-false}" /p:CreateNewDatabase=True \
      "/p:ExcludeObjectTypes=Users;Logins;RoleMembership;Permissions;Credentials;DatabaseScopedCredentials;ApplicationRoles;DatabaseRoles" \
      /Quiet:True
  fi
elif [ "$MOTOR" = postgres ]; then
  export PGSSLMODE="${PG_SSLMODE:-prefer}"
  val() { PGPASSWORD="$VAL_SENHA" psql -X -q -v ON_ERROR_STOP=1 -h "$VAL_HOST" -p "$VAL_PORTA" -U "$VAL_USUARIO" "$@"; }
  if [ "$acao" = dropar ]; then
    val -d postgres -c "DROP DATABASE IF EXISTS \"$nome\" WITH (FORCE)" -c "DROP DATABASE IF EXISTS \"${nome}_plano\" WITH (FORCE)"
  else
    exigir ALVO_HOST ALVO_PORTA ALVO_BANCO ALVO_USUARIO ALVO_SENHA
    servidor="$(PGPASSWORD="$ALVO_SENHA" psql -X -At -h "$ALVO_HOST" -p "$ALVO_PORTA" -U "$ALVO_USUARIO" -d "$ALVO_BANCO" -c 'SHOW server_version_num')"
    cliente="$(pg_dump --version | grep -oE '[0-9]+' | head -1)"
    [ "$cliente" -ge "$((servidor / 10000))" ] || falha "pg_dump $cliente é mais antigo que o servidor $((servidor / 10000)); instale o cliente da mesma versão principal"
    val -d postgres -c "CREATE DATABASE \"$nome\"" -c "CREATE DATABASE \"${nome}_plano\""
    PGPASSWORD="$ALVO_SENHA" pg_dump -h "$ALVO_HOST" -p "$ALVO_PORTA" -U "$ALVO_USUARIO" -d "$ALVO_BANCO" \
      --schema-only --no-owner --no-privileges -n "${SCHEMA_PG:-public}" -f "$SAIDA/alvo.sql"
    # O banco acabou de nascer: tira o schema vazio para o dump recriá-lo (pg_dump -n public emite CREATE SCHEMA public).
    val -d "$nome" -c "DROP SCHEMA IF EXISTS \"${SCHEMA_PG:-public}\" CASCADE"
    val -d "$nome" -f "$SAIDA/alvo.sql" >/dev/null
  fi
else
  falha "MOTOR deve ser sqlserver ou postgres"
fi
echo "banco_temporario: $acao $nome ok"
