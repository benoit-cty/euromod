// The LLM settings dialog's vocabulary and its pure rules (LlmSettingsDialog.svelte).
//
// What an analyst may change while everything runs: the model of each role, the
// models the pickers offer, and the address and routing of an OpenAI-compatible
// endpoint. Never a key: keys stay in the worker's .env (ADR 0004). The database
// refuses anything else (ops.set_llm_settings); these rules only give feedback
// before a save.

/** The model roles, as the .env names them; an empty one falls back as `fallback` says. */
export const ROLES = [
  {
    key: 'WORKFLOW_MODEL',
    label: 'Default model',
    hint: 'What a job runs on when it names no model; offered first in every picker.',
    fallback: 'mock/extractor',
  },
  {
    key: 'WORKFLOW_CRITIQUE_MODEL',
    label: 'Critique model',
    hint: 'Checks every proposal of a parameter run.',
    fallback: 'the default model',
  },
  {
    key: 'EVAL_CRITIQUE_MODEL',
    label: 'Evaluation judge',
    hint: 'Pinned critique of an evaluation run.',
    fallback: 'the model under test judges itself',
  },
  {
    key: 'EVAL_BUILDER_MODEL',
    label: 'Golden-case drafter',
    hint: 'Drafts golden cases (not a mock model).',
    fallback: 'the default model',
  },
  {
    key: 'EUROMOD_TRANSLATE_MODEL',
    label: 'Translation model',
    hint: 'Translates the corpus and the parameter texts (not a mock model).',
    fallback: 'the default model',
  },
];

/** The models the pickers offer after the default one. */
export const OFFERED = 'WORKER_MODELS';

/** Built-in providers: their address and key live in the worker's .env only. */
export const BUILTIN_PROVIDERS = ['anthropic', 'openai', 'azure_openai', 'openrouter', 'together', 'mock'];

/** The settings of one OpenAI-compatible endpoint `<name>/`. */
export const ENDPOINT_FIELDS = [
  { suffix: 'BASE_URL', label: 'Address', placeholder: 'http://gpu-box:8000/v1' },
  { suffix: 'RESPONSES_MODELS', label: 'Responses API models', placeholder: 'none (regular expression)' },
  { suffix: 'MAX_RETRIES', label: 'Retries', placeholder: '10' },
];

const MODEL = /^[a-z][a-z0-9_]*\/[^\s,]+$/;
const ENDPOINT_KEY = /^([A-Z][A-Z0-9_]*)_LLM_(BASE_URL|RESPONSES_MODELS|MAX_RETRIES)$/;
const NAME = /^[a-z][a-z0-9_]*$/;

/** `local`, `BASE_URL` → `LOCAL_LLM_BASE_URL`. */
export function endpointKey(name, suffix) {
  return `${name.toUpperCase()}_LLM_${suffix}`;
}

/** The endpoint a setting belongs to (`LOCAL_LLM_BASE_URL` → `local`), else null. */
export function endpointOf(key) {
  const m = ENDPOINT_KEY.exec(key);
  return m ? m[1].toLowerCase() : null;
}

/** Every endpoint named by a key of these maps, sorted. */
export function endpointNames(...maps) {
  const names = new Set();
  for (const map of maps)
    for (const key of Object.keys(map ?? {})) {
      const name = endpointOf(key);
      if (name && !BUILTIN_PROVIDERS.includes(name)) names.add(name);
    }
  return [...names].sort();
}

/** Why `name` cannot be a new endpoint, or ''. */
export function endpointNameProblem(name, existing = []) {
  if (!NAME.test(name)) return 'lower-case letters, digits and _, starting with a letter';
  if (BUILTIN_PROVIDERS.includes(name)) return `${name}/ is a built-in provider`;
  if (existing.includes(name)) return `${name}/ is already listed`;
  return '';
}

/** The models of a list typed one per line or comma-separated, trimmed, once each. */
export function splitModels(text) {
  return [
    ...new Set(
      String(text ?? '')
        .split(/[\n,]/)
        .map((s) => s.trim())
        .filter(Boolean),
    ),
  ];
}

/** A value as it is stored: the offered list comma-separated, the rest trimmed; '' = none. */
export function normalise(key, value) {
  if (key === OFFERED) return splitModels(value).join(',');
  return String(value ?? '').trim();
}

/** Why `value` cannot be stored under `key`, or '' (the database decides; this is feedback). */
export function valueProblem(key, value) {
  const v = normalise(key, value);
  if (!v) return '';
  if (ROLES.some((r) => r.key === key)) return MODEL.test(v) ? '' : 'one model, "<provider>/<model>"';
  if (key === OFFERED) {
    const bad = splitModels(v).filter((m) => !MODEL.test(m));
    return bad.length ? `not "<provider>/<model>": ${bad.join(', ')}` : '';
  }
  if (key.endsWith('_LLM_BASE_URL') && !/^https?:\/\/[^\s@/]+(\/[^\s@]*)?$/.test(v))
    return 'an http(s) address, with no user or password in it';
  if (key.endsWith('_LLM_MAX_RETRIES') && !/^[0-9]{1,3}$/.test(v)) return 'a whole number (0–999)';
  return '';
}

/**
 * The changes from `saved` to `draft` as the database takes them: {key: value | null},
 * null when a setting goes back to the worker's .env. Keys whose value did not change
 * are left out.
 */
export function changes(saved, draft) {
  const out = {};
  for (const key of new Set([...Object.keys(saved ?? {}), ...Object.keys(draft ?? {})])) {
    const before = normalise(key, saved?.[key]);
    const after = normalise(key, draft?.[key]);
    if (before !== after) out[key] = after || null;
  }
  return out;
}

/** The app's settings as a map, from the `overrides` rows. */
export function overrideMap(rows) {
  return Object.fromEntries((rows ?? []).map((r) => [r.key, r.value]));
}
