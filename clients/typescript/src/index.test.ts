import { describe, it, expect } from 'vitest';
import { EvalSuiteBuilder, parseTestCases } from './index.js';

describe('EvalSuiteBuilder', () => {
  it('builds a suite and records actual results', async () => {
    const suite = new EvalSuiteBuilder('support-qa')
      .addCase({
        id: 'tc-1',
        input: { question: 'How do I reset my password?', context: 'Click Forgot Password.' },
        expected: { mustContain: ['Forgot Password'] },
      });

    const cases = await suite.run(async (q, ctx) => ({
      answer: 'Click the Forgot Password link.',
      context: ctx,
    }));

    expect(cases).toHaveLength(1);
    expect(cases[0]?.actual?.answer).toContain('Forgot Password');
    expect(cases[0]?.actual?.latencyMs).toBeGreaterThanOrEqual(0);
  });

  it('serializes to the CLI JSON shape and round-trips', async () => {
    const suite = new EvalSuiteBuilder('s').addCase({
      id: 'tc-1',
      input: { question: 'q' },
      expected: { answer: 'a' },
    });
    await suite.run(async () => ({ answer: 'a', latencyMs: 50, costUsd: 0.001 }));

    const json = suite.toJSON();
    const parsed = parseTestCases(json);
    expect(parsed[0]?.id).toBe('tc-1');
    expect(parsed[0]?.actual?.costUsd).toBe(0.001);
  });

  it('supports chaining addCases', () => {
    const suite = new EvalSuiteBuilder('s').addCases([
      { id: 'a', input: { question: '1' }, expected: {} },
      { id: 'b', input: { question: '2' }, expected: {} },
    ]);
    expect(suite.getCases()).toHaveLength(2);
  });
});
