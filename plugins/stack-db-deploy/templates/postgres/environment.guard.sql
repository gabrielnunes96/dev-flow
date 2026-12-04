-- Guard de ambiente: falha se o deploy estiver apontado para o banco errado.
-- Uso: psql -v ON_ERROR_STOP=1 -v banco=<banco> -v ambiente=<ambiente> -f environment.guard.sql
SELECT current_database() = :'banco' AS ok \gset
\if :ok
\else
  \echo 'Guard: current_database() diferente do esperado.'
  \quit 3
\endif
DO $$ BEGIN
  IF to_regclass('public.__environment') IS NULL THEN
    RAISE EXCEPTION 'Guard: tabela public.__environment ausente no alvo.';
  END IF;
END $$;
SELECT EXISTS (SELECT 1 FROM public.__environment WHERE ambiente = :'ambiente') AS ok_amb \gset
\if :ok_amb
\else
  \echo 'Guard: marcador de ambiente diferente do esperado.'
  \quit 3
\endif
