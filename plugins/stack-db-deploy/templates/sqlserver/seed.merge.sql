-- Seed idempotente (roda depois do schema, a cada deploy). Trocar <Tabela>, colunas e valores.
SET XACT_ABORT ON;
BEGIN TRAN;
MERGE dbo.<Tabela> WITH (HOLDLOCK) AS alvo
USING (VALUES
    (1, N'Ativo'),
    (2, N'Inativo')
) AS origem (Id, Descricao)
ON alvo.Id = origem.Id
-- EXCEPT compara NULL como valor (o "<>" não atualizaria quando um dos lados for NULL).
WHEN MATCHED AND EXISTS (SELECT alvo.Descricao EXCEPT SELECT origem.Descricao) THEN
    UPDATE SET Descricao = origem.Descricao
WHEN NOT MATCHED BY TARGET THEN
    INSERT (Id, Descricao) VALUES (origem.Id, origem.Descricao);
-- Só inclua WHEN NOT MATCHED BY SOURCE THEN DELETE se a tabela for 100% domínio controlado pelo Git.
COMMIT;
