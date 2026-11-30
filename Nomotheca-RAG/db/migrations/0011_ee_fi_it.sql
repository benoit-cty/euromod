-- 0011 — Estonia, Finland and Italy: languages, jurisdictions and sources.
--
-- The first three member states added after the five pilots: their official
-- source serves dated consolidated texts as XML with no key, no registration
-- and no notice to its operator (Nomotheca-RAG/EU_sources_survey.md).
-- Ingest: `cli instrument ee|fi|it <id>`. Fresh volumes get the same rows from
-- schema.sql and seed.sql. Idempotent.

BEGIN;

-- PostgreSQL 17 ships a Finnish, a Swedish and an Italian stemmer, none for
-- Estonian (same fallback as Lithuanian). Swedish is listed because Finnish
-- statutes are authentic in both languages; the adapter reads the Finnish text.
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_ts_config WHERE cfgname = 'fts_et') THEN
    CREATE TEXT SEARCH CONFIGURATION fts_et (COPY = simple);
    ALTER  TEXT SEARCH CONFIGURATION fts_et
      ALTER MAPPING FOR hword, hword_part, word WITH unaccent, simple;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_ts_config WHERE cfgname = 'fts_fi') THEN
    CREATE TEXT SEARCH CONFIGURATION fts_fi (COPY = finnish);
    ALTER  TEXT SEARCH CONFIGURATION fts_fi
      ALTER MAPPING FOR hword, hword_part, word WITH unaccent, finnish_stem;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_ts_config WHERE cfgname = 'fts_sv') THEN
    CREATE TEXT SEARCH CONFIGURATION fts_sv (COPY = swedish);
    ALTER  TEXT SEARCH CONFIGURATION fts_sv
      ALTER MAPPING FOR hword, hword_part, word WITH unaccent, swedish_stem;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_ts_config WHERE cfgname = 'fts_it') THEN
    CREATE TEXT SEARCH CONFIGURATION fts_it (COPY = italian);
    ALTER  TEXT SEARCH CONFIGURATION fts_it
      ALTER MAPPING FOR hword, hword_part, word WITH unaccent, italian_stem;
  END IF;
END $$;

INSERT INTO lang_fts_config (lang, config, notes) VALUES
  ('et', 'fts_et', 'simple fallback; PostgreSQL 17 has no Estonian stemmer'),
  ('fi', 'fts_fi', 'finnish stemmer + unaccent'),
  ('sv', 'fts_sv', 'swedish stemmer + unaccent'),
  ('it', 'fts_it', 'italian stemmer + unaccent')
ON CONFLICT (lang) DO NOTHING;

INSERT INTO jurisdictions (code, name, official_langs, metadata) VALUES
  ('EE', 'Estonia', '{et}',    '{}'),
  ('FI', 'Finland', '{fi,sv}', '{"authenticity_note": "statutes are authentic in Finnish and Swedish; the adapter reads the Finnish text"}'),
  ('IT', 'Italy',   '{it}',    '{}')
ON CONFLICT (code) DO NOTHING;

INSERT INTO sources (jurisdiction_id, code, name, base_url, id_system, supports_eli, supports_point_in_time, fetch_skill, terms) VALUES
  ((SELECT id FROM jurisdictions WHERE code = 'EE'), 'EE-RT',         'Riigi Teataja',                          'https://www.riigiteataja.ee', 'rt_globaal_id', false, true, 'skills/ee-rt',         '{"note": "official gazette; one XML per dated version (terviktekst), each with its validity start and end; keyless"}'),
  ((SELECT id FROM jurisdictions WHERE code = 'FI'), 'FI-FINLEX',     'Finlex open data (consolidated statutes)', 'https://opendata.finlex.fi',  'finlex_akn',    true,  true, 'skills/fi-finlex',     '{"note": "Akoma Ntoso XML, one file per consolidated version (fin@YYYYNNNN = last amending statute); keyless, a User-Agent header is required; informational consolidation"}'),
  ((SELECT id FROM jurisdictions WHERE code = 'IT'), 'IT-NORMATTIVA', 'Normattiva (open data)',                 'https://www.normattiva.it',   'urn_nir',       true,  true, 'skills/it-normattiva', '{"note": "Akoma Ntoso XML, the text in force on any date; keyless, CC BY 4.0"}')
ON CONFLICT (code) DO NOTHING;

COMMIT;
