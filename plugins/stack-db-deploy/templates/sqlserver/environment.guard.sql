-- Guard de ambiente: falha se o deploy estiver apontado para o banco errado.
-- Uso: sqlcmd -b -v Banco="<Banco>" Ambiente="<ambiente>" -i environment.guard.sql
IF DB_NAME() <> N'$(Banco)'
    THROW 50001, N'Guard: DB_NAME() diferente do esperado.', 1;
IF OBJECT_ID(N'dbo.__Environment') IS NULL
    THROW 50002, N'Guard: tabela dbo.__Environment ausente no alvo.', 1;
IF NOT EXISTS (SELECT 1 FROM dbo.__Environment WHERE Ambiente = N'$(Ambiente)')
    THROW 50003, N'Guard: marcador de ambiente diferente do esperado.', 1;
