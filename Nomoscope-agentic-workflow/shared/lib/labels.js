// Plain-language wording for the pipeline's machine vocabulary.
//
// The database and the pipeline speak in enum values (`not_found`,
// `national_team_source`, `escalated`…). Reviewers should not have to learn
// them to use the UI: every badge goes through here, and the raw value stays
// in the badge's tooltip for whoever needs it. The CSS class keeps the raw
// value too, so colours do not depend on the wording.

const ROUTING = {
  changed: { label: 'Change proposed', hint: 'The law states a different value from the one EUROMOD holds.' },
  new: { label: 'New value', hint: 'EUROMOD holds no value for this year; the law states one.' },
  unchanged: { label: 'No change', hint: 'The law confirms the value EUROMOD already holds.' },
  derived: { label: 'Calculated', hint: 'The value is computed from figures quoted from the law.' },
  not_found: { label: 'Not found', hint: 'No text in the library states this value.' },
  provisional: {
    label: 'Needs newer law',
    hint: 'The evidence is probably last year’s value; this year’s act seems to be missing.',
  },
  national_team_source: {
    label: 'National team',
    hint: 'Supplied by the national team, not derived from legislation.',
  },
};

const STATUS = {
  pending: { label: 'To review', hint: 'Waiting for a decision.' },
  accepted: { label: 'Accepted', hint: 'Accepted as proposed.' },
  edited: { label: 'Accepted (edited)', hint: 'Accepted after the reviewer corrected it.' },
  rejected: { label: 'Rejected', hint: 'Rejected by the reviewer.' },
  escalated: { label: 'Sent to national team', hint: 'Escalated to the national team.' },
};

const VERDICT = {
  pass: { label: 'Checks passed', hint: 'The automatic checks found no problem.' },
  fail: { label: 'Checks failed', hint: 'The automatic checks found at least one problem.' },
};

// Instrument types as the ingesters store them (per-country vocabulary,
// `instruments.instrument_type`): the national term, with what it is in English.
const INSTRUMENT_TYPE = {
  // FR
  code: { label: 'Code', hint: 'A consolidated code (CGI, code de la sécurité sociale…).' },
  loi: { label: 'Loi', hint: 'Act of Parliament.' },
  ordonnance: { label: 'Ordonnance', hint: 'Government order with the force of law.' },
  decret: { label: 'Décret', hint: 'Government decree.' },
  arrete: { label: 'Arrêté', hint: 'Ministerial order.' },
  circulaire: { label: 'Circulaire', hint: 'Administrative circular.' },
  instruction: { label: 'Instruction', hint: 'Administrative instruction.' },
  doctrine: { label: 'Doctrine (BOFiP)', hint: 'Tax administration doctrine.' },
  avis: { label: 'Avis', hint: 'Notice or opinion published in the Journal officiel.' },
  deliberation: { label: 'Délibération', hint: 'Decision of a collegial body.' },
  collective_agreement: { label: 'Collective agreement', hint: 'Agreement of the social partners (KALI).' },
  accord_collectif: { label: 'Collective agreement', hint: 'Agreement of the social partners.' },
  // ES
  ley: { label: 'Ley', hint: 'Act of Parliament.' },
  ley_organica: { label: 'Ley orgánica', hint: 'Organic act.' },
  ley_foral: { label: 'Ley foral', hint: 'Act of Navarre.' },
  real_decreto: { label: 'Real decreto', hint: 'Royal decree (government regulation).' },
  real_decreto_ley: { label: 'Real decreto-ley', hint: 'Royal decree-law (urgent government legislation).' },
  real_decreto_legislativo: {
    label: 'Real decreto legislativo',
    hint: 'Royal legislative decree (consolidated text).',
  },
  decreto: { label: 'Decreto', hint: 'Decree (regional government).' },
  decreto_ley: { label: 'Decreto-ley', hint: 'Decree-law (regional government).' },
  decreto_legislativo: { label: 'Decreto legislativo', hint: 'Legislative decree (consolidated text).' },
  orden: { label: 'Orden', hint: 'Ministerial order.' },
  resolucion: { label: 'Resolución', hint: 'Administrative resolution.' },
  correccion_errores_o_erratas: { label: 'Corrección de errores', hint: 'Correction of errors in a published text.' },
  sentencia: { label: 'Sentencia', hint: 'Court judgment.' },
  // IE
  act: { label: 'Act', hint: 'Act of the Oireachtas.' },
  statutory_instrument: { label: 'Statutory instrument', hint: 'Secondary legislation (S.I.).' },
  // LT
  istatymas: { label: 'Įstatymas', hint: 'Law (Seimas).' },
  nutarimas: { label: 'Nutarimas', hint: 'Government resolution.' },
  isakymas: { label: 'Įsakymas', hint: 'Ministerial order.' },
  sprendimas: { label: 'Sprendimas', hint: 'Decision.' },
  potvarkis: { label: 'Potvarkis', hint: 'Directive.' },
  // NL
  wet: { label: 'Wet', hint: 'Act of Parliament.' },
  AMvB: { label: 'AMvB', hint: 'Order in Council (algemene maatregel van bestuur).' },
  'ministeriele-regeling': { label: 'Ministeriële regeling', hint: 'Ministerial regulation.' },
  beleidsregel: { label: 'Beleidsregel', hint: 'Policy rule.' },
  toelichting: { label: 'Toelichting', hint: 'Explanatory memorandum.' },
  mededeling: { label: 'Mededeling', hint: 'Official announcement.' },
  zbo: { label: 'ZBO regulation', hint: 'Regulation of an independent administrative body.' },
  // every country
  country_report: { label: 'Country Report', hint: 'EUROMOD Country Report: context, never cited as evidence.' },
  other: { label: 'Other document', hint: 'A contributed document of no named kind (guidance).' },
};

const TRUST = {
  evidence: { label: 'Legislation', hint: 'A statute-level text.' },
  guidance: { label: 'Guidance', hint: 'A circular or doctrine: citable, but not legislation.' },
  context: { label: 'Background', hint: 'Context only, never cited as evidence.' },
};

const AUTHENTICITY = {
  authentic: { label: 'Original', hint: 'The text as enacted, in its own language.' },
  official_translation: { label: 'Official translation', hint: 'A translation published by the authorities.' },
  machine_translation: {
    label: 'Machine translation',
    hint: 'Translated by a language model: never quoted as evidence.',
  },
};

const VERSION_STATUS = {
  in_force: { label: 'In force', hint: 'This version applies on the date searched.' },
  repealed: { label: 'Repealed', hint: 'No longer in force.' },
  not_yet_in_force: { label: 'Not yet in force', hint: 'Enacted, applies from a later date.' },
  suspended: { label: 'Suspended', hint: 'In force but suspended.' },
  unknown: { label: 'Status unknown', hint: 'The source does not say.' },
};

// How a passage reached the assistant (a review item's retrieval trace).
const RETRIEVAL_METHOD = {
  hybrid: { label: 'Search', hint: 'Found by the search over words and meaning.' },
  fts: { label: 'Word search', hint: 'Found by the full-text search.' },
  citation: { label: 'Cited', hint: 'Named by a citation the parameter carries.' },
  later_in_year: { label: 'Later this year', hint: 'A version entering into force after 1 July and by 31 December.' },
  later_amendment: {
    label: 'Later amendment',
    hint: 'A later text amending the same section as the quoted amending provision, put in view by the critique.',
  },
  delegated: {
    label: 'Made under it',
    hint: 'A statutory instrument or order made under a retrieved provision of its parent act, found through the link the ingester records from its enabling words.',
  },
  amending: {
    label: 'Amends it',
    hint: 'A text that amended a retrieved section of an act held as enacted (a Finance Act amending the Taxes Consolidation Act), in force on the reference date.',
  },
  located: { label: 'Looked up', hint: 'Fetched because the assistant named it as missing.' },
  sibling: { label: 'Same act', hint: 'Another article of an act already retrieved.' },
  country_report: { label: 'Country Report', hint: 'Background from the EUROMOD Country Report, never evidence.' },
  manual: { label: 'Added by hand', hint: 'Added by a person.' },
  external: {
    label: 'Cited by an external assistant',
    hint: 'The passage an analyst’s own assistant cited in a finding submitted through the Nómos MCP server.',
  },
};

const JOB_TYPE = {
  workflow: { label: 'Parameter check', hint: 'The assistant checks parameters against the law.' },
  ingest: { label: 'Import', hint: 'A law or document fetched into the library.' },
  embed: { label: 'Make texts searchable', hint: 'Embeddings for texts that have none.' },
  translate: { label: 'Translation', hint: 'Machine translation of texts.' },
  'translate-params': { label: 'Parameter translation', hint: 'Machine translation of parameter texts.' },
  eval: { label: 'Evaluation', hint: 'A run over the golden set.' },
  encode: { label: 'Search', hint: 'A query encoded for the meaning search.' },
  impact: { label: 'Impact estimate', hint: 'Energy and carbon of the traced model calls.' },
  chat: { label: 'Chat question', hint: 'A question to the legislation chat.' },
  'draft-golden': { label: 'Golden-set draft', hint: 'Draft golden cases built for review.' },
};

const JOB_STATUS = {
  queued: { label: 'Waiting', hint: 'In the queue until a worker slot is free.' },
  running: { label: 'Running', hint: 'A worker is running it.' },
  waiting: { label: 'Waiting for the GPU', hint: 'Running, but another embeddings build holds the GPU.' },
  succeeded: { label: 'Done', hint: 'Finished successfully.' },
  failed: { label: 'Failed', hint: 'Stopped on an error.' },
  cancelled: { label: 'Cancelled', hint: 'Stopped on request.' },
};

const COUNTRIES = {
  BE: 'Belgium',
  EE: 'Estonia',
  ES: 'Spain',
  FI: 'Finland',
  FR: 'France',
  IE: 'Ireland',
  IT: 'Italy',
  LT: 'Lithuania',
  NL: 'Netherlands',
};

function humanize(value) {
  if (value == null || value === '') return '—';
  const text = String(value).replaceAll('_', ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function lookup(table, value) {
  const entry = table[value];
  return entry ? { ...entry, raw: value } : { label: humanize(value), hint: '', raw: value };
}

export const routingLabel = (value) => lookup(ROUTING, value);
export const statusLabel = (value) => lookup(STATUS, value);
export const verdictLabel = (value) => lookup(VERDICT, value);
export const trustLabel = (value) => lookup(TRUST, value);
export const instrumentTypeLabel = (value) => lookup(INSTRUMENT_TYPE, value);
export const authenticityLabel = (value) => lookup(AUTHENTICITY, value);
export const versionStatusLabel = (value) => lookup(VERSION_STATUS, value);
export const retrievalLabel = (value) => lookup(RETRIEVAL_METHOD, value);
export const jobTypeLabel = (value) => lookup(JOB_TYPE, value);
export const jobStatusLabel = (value) => lookup(JOB_STATUS, value);
export const countryName = (code) => COUNTRIES[code] ?? code ?? '—';
export { humanize };

/** Postgres `timestamptz::text` ("2026-11-10 12:00:00.12+00") as epoch ms;
 *  WebKit's Date.parse refuses the space and the bare "+00" offset. */
export function parseTimestamp(text) {
  if (!text) return NaN;
  const iso = String(text)
    .trim()
    .replace(' ', 'T')
    .replace(/([+-]\d{2})$/, '$1:00');
  return Date.parse(iso);
}

/** "3 minutes ago", "yesterday", or a date: for timestamps a person reads. */
export function relativeTime(iso, now = Date.now()) {
  if (!iso) return '—';
  const then = parseTimestamp(iso);
  if (Number.isNaN(then)) return String(iso);
  const s = Math.round((now - then) / 1000);
  if (s < 45) return 'just now';
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h} h ago`;
  const d = Math.round(h / 24);
  if (d === 1) return 'yesterday';
  if (d < 7) return `${d} days ago`;
  return new Date(then).toISOString().slice(0, 10);
}
