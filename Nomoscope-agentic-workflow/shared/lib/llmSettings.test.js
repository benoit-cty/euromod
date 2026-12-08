import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  changes,
  endpointKey,
  endpointNameProblem,
  endpointNames,
  endpointOf,
  normalise,
  overrideMap,
  splitModels,
  valueProblem,
} from './llmSettings.js';

test('only what changed is sent, and an emptied setting goes back to the .env', () => {
  const saved = { WORKFLOW_MODEL: 'jrc/gpt-6.1-sol', WORKER_MODELS: 'jrc/a,jrc/b' };
  const draft = { WORKFLOW_MODEL: '  ', WORKER_MODELS: 'jrc/a\njrc/b\n', LOCAL_LLM_BASE_URL: 'http://h:1/v1' };
  assert.deepEqual(changes(saved, draft), { WORKFLOW_MODEL: null, LOCAL_LLM_BASE_URL: 'http://h:1/v1' });
  assert.deepEqual(changes(saved, { ...saved }), {});
});

test('the offered list is typed one per line or with commas, stored once each with commas', () => {
  assert.deepEqual(splitModels('jrc/a, jrc/b\n\njrc/a\n'), ['jrc/a', 'jrc/b']);
  assert.equal(normalise('WORKER_MODELS', 'jrc/a\n jrc/b'), 'jrc/a,jrc/b');
});

test('endpoint settings are named after the endpoint', () => {
  assert.equal(endpointKey('local_gpu', 'BASE_URL'), 'LOCAL_GPU_LLM_BASE_URL');
  assert.equal(endpointOf('LOCAL_GPU_LLM_MAX_RETRIES'), 'local_gpu');
  assert.equal(endpointOf('JRC_LLM_API_KEY'), null);
  assert.deepEqual(endpointNames({ JRC_LLM_BASE_URL: 'x', WORKFLOW_MODEL: 'y' }, { LOCAL_LLM_RESPONSES_MODELS: 'z' }), [
    'jrc',
    'local',
  ]);
  assert.equal(endpointNameProblem('local', ['jrc']), '');
  assert.match(endpointNameProblem('openai'), /built-in/);
  assert.match(endpointNameProblem('jrc', ['jrc']), /already/);
  assert.match(endpointNameProblem('Local-1'), /lower-case/);
});

test('a value the database would refuse is flagged before saving', () => {
  assert.equal(valueProblem('WORKFLOW_MODEL', 'jrc/gpt-6.1-sol'), '');
  assert.equal(valueProblem('WORKFLOW_MODEL', ''), '');
  assert.match(valueProblem('WORKFLOW_MODEL', 'gpt-4'), /provider/);
  assert.match(valueProblem('WORKER_MODELS', 'jrc/a\nnope'), /nope/);
  assert.match(valueProblem('LOCAL_LLM_BASE_URL', 'http://u:p@h/v1'), /no user or password/);
  assert.equal(valueProblem('LOCAL_LLM_BASE_URL', 'https://h:8000/v1'), '');
  assert.match(valueProblem('LOCAL_LLM_MAX_RETRIES', 'ten'), /whole number/);
});

test('the saved settings are read from their rows', () => {
  assert.deepEqual(overrideMap([{ key: 'WORKFLOW_MODEL', value: 'mock/extractor', set_by: 'jrc' }]), {
    WORKFLOW_MODEL: 'mock/extractor',
  });
  assert.deepEqual(overrideMap(null), {});
});
