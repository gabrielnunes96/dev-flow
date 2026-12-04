-- Seed idempotente (roda depois do schema, a cada deploy). Trocar <tabela>, colunas e valores.
BEGIN;
INSERT INTO <tabela> (id, descricao) VALUES
    (1, 'Ativo'),
    (2, 'Inativo')
ON CONFLICT (id) DO UPDATE SET descricao = EXCLUDED.descricao
WHERE <tabela>.descricao IS DISTINCT FROM EXCLUDED.descricao;
COMMIT;
