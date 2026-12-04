-- Pré-deploy de única vez: rename preservando dados (o pgschema não tem rename e faria DROP+ADD).
-- Idempotente: só renomeia se a coluna antiga ainda existir e a nova não. Trocar <schema>, <tabela> e colunas.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_schema = '<schema>' AND table_name = '<tabela>' AND column_name = '<coluna_antiga>')
       AND NOT EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_schema = '<schema>' AND table_name = '<tabela>' AND column_name = '<coluna_nova>') THEN
        EXECUTE format('ALTER TABLE %I.%I RENAME COLUMN %I TO %I', '<schema>', '<tabela>', '<coluna_antiga>', '<coluna_nova>');
    END IF;
END $$;
