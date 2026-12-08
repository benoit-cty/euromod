import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  coverageYears,
  filterInstruments,
  filterUnits,
  instrumentGaps,
  originalTitle,
  shortCitation,
  typeSummary,
  validitySpan,
  versionSpan,
} from './countryLibrary.js';

const law = {
  national_id: 'JORFTEXT1',
  instrument_type: 'loi',
  source_trust_class: 'evidence',
  title: 'Loi de finances pour 2025',
  dated: '2025-02-14',
  valid_from: '2025-02-16',
  valid_to: null,
  in_force_today: true,
  versions: 3,
  years: [2025, 2026, 2027],
  chunks: 10,
  embedded_chunks: 10,
};
const decree = {
  national_id: 'JORFTEXT2',
  instrument_type: 'decret',
  source_trust_class: 'evidence',
  title: 'Décret RSA',
  dated: null,
  valid_from: '2023-04-01',
  valid_to: '2025-01-01',
  in_force_today: false,
  versions: 1,
  years: [2023, 2024],
  chunks: 4,
  embedded_chunks: 2,
};
const report = {
  national_id: 'CR',
  instrument_type: 'country_report',
  source_trust_class: 'context',
  title: 'Country Report',
  dated: null,
  valid_from: null,
  valid_to: null,
  versions: 0,
  years: [],
  chunks: 0,
  embedded_chunks: 0,
};

test('coverageYears runs to next year', () => {
  assert.deepEqual(coverageYears(2024, new Date('2026-12-01')), [2024, 2025, 2026, 2027]);
});

test('typeSummary counts per year and puts context last', () => {
  const rows = typeSummary([report, decree, law, { ...law, national_id: 'X', years: [2026] }], [2024, 2025, 2026]);
  assert.deepEqual(
    rows.map((r) => r.type),
    ['loi', 'decret', 'country_report'],
  );
  assert.deepEqual(rows[0].perYear, { 2024: 0, 2025: 1, 2026: 2 });
  assert.equal(rows[1].first, 2023); // undated: the start of its text
  assert.equal(rows[2].first, null);
});

test('filterInstruments by query, type and year', () => {
  const all = [law, decree, report];
  assert.deepEqual(filterInstruments(all, { query: 'rsa' }), [decree]);
  assert.deepEqual(filterInstruments(all, { query: 'jorftext1' }), [law]);
  assert.deepEqual(filterInstruments(all, { type: 'loi' }), [law]);
  assert.deepEqual(filterInstruments(all, { year: 2024 }), [decree]);
  assert.equal(filterInstruments(all).length, 3);
});

test('validitySpan reads the half-open range', () => {
  assert.equal(validitySpan(law), '2025 → in force');
  assert.equal(validitySpan(decree), '2023 – 2024');
  assert.equal(validitySpan(report), 'no text');
});

test('instrumentGaps', () => {
  assert.deepEqual(instrumentGaps(law), []);
  assert.deepEqual(instrumentGaps(decree), ['not yet searchable']);
  assert.deepEqual(instrumentGaps(report), ['no text']);
});

test('shortCitation drops the bare identifier, keeps a titled citation', () => {
  assert.equal(shortCitation('LEGITEXT000006074228, art. R323-11', 'LEGITEXT000006074228'), 'art. R323-11');
  assert.equal(shortCitation('CGI, art. 197', 'LEGITEXT000006069577'), 'CGI, art. 197');
  assert.equal(shortCitation(null, 'X'), '—');
});

test('originalTitle prefers an original language over English', () => {
  assert.equal(originalTitle({ en: 'Highway Code', fr: 'Code de la route' }), 'Code de la route');
  assert.equal(originalTitle({ en: 'Finance Act 2024' }), 'Finance Act 2024');
  assert.equal(originalTitle('plain'), 'plain');
});

test('filterUnits keeps the containers of a matching article', () => {
  const units = [
    { label: 'Titre I', is_container: true, depth: 0, in_force_today: false },
    { label: 'art. 1', is_container: false, depth: 1, in_force_today: true },
    { label: 'art. 2', is_container: false, depth: 1, in_force_today: false },
    { label: 'Titre II', is_container: true, depth: 0, in_force_today: false },
    { label: 'art. 30', is_container: false, depth: 1, in_force_today: true },
  ];
  assert.deepEqual(
    filterUnits(units, { query: 'art. 2' }).map((u) => u.label),
    ['Titre I', 'art. 2'],
  );
  assert.deepEqual(
    filterUnits(units, { inForceOnly: true }).map((u) => u.label),
    ['Titre I', 'art. 1', 'Titre II', 'art. 30'],
  );
  assert.equal(filterUnits(units).length, 5);
});

test('versionSpan reads the half-open range as days', () => {
  assert.equal(versionSpan('2022-01-01', null), 'since 1 Jan 2022');
  assert.equal(versionSpan('2016-01-01', '2017-01-01'), '1 Jan 2016 – 31 Dec 2016');
  assert.equal(versionSpan(null, null), 'undated');
});
