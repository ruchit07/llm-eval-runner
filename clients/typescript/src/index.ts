/**
 * TypeScript client for llm-eval-runner.
 *
 * Use this in a TypeScript codebase to build the `test-cases.json` (with
 * `actual` results) that the Python `llm-eval` CLI grades in CI. This keeps
 * one grading implementation (Python) as the source of truth while letting
 * TS apps produce the inputs ergonomically.
 */

export interface TestCaseExpected {
  answer?: string;
  mustContain?: string[];
  mustNotContain?: string[];
}

export interface TestCaseInput {
  question: string;
  context?: string;
}

export interface ActualResult {
  answer: string;
  context?: string;
  latencyMs?: number;
  costUsd?: number;
}

export interface TestCase {
  id: string;
  input: TestCaseInput;
  expected: TestCaseExpected;
  actual?: ActualResult;
}

export interface Thresholds {
  accuracy?: number;
  groundedness?: number;
  faithfulness?: number;
  latencyP95Ms?: number;
  costPerQueryUsd?: number;
}

/** A function that runs your AI feature for one question. */
export type RunFn = (question: string, context?: string) => Promise<ActualResult>;

/**
 * Builder for an eval suite. Define cases, run them against your feature,
 * and serialize a test-cases.json that the Python CLI grades.
 */
export class EvalSuiteBuilder {
  private cases: TestCase[] = [];

  constructor(public readonly name: string) {}

  addCase(testCase: TestCase): this {
    this.cases.push(testCase);
    return this;
  }

  addCases(testCases: TestCase[]): this {
    this.cases.push(...testCases);
    return this;
  }

  /** Runs each case through your feature and records the `actual` result. */
  async run(runFn: RunFn): Promise<TestCase[]> {
    const out: TestCase[] = [];
    for (const tc of this.cases) {
      const start = Date.now();
      const actual = await runFn(tc.input.question, tc.input.context);
      out.push({
        ...tc,
        actual: {
          ...actual,
          latencyMs: actual.latencyMs ?? Date.now() - start,
          context: actual.context ?? tc.input.context,
        },
      });
    }
    this.cases = out;
    return out;
  }

  /** Serializes to the JSON shape the Python `llm-eval run` CLI expects. */
  toJSON(): string {
    return JSON.stringify(this.cases, null, 2);
  }

  getCases(): TestCase[] {
    return this.cases;
  }
}

/** Loads test cases from a JSON string (the inverse of toJSON). */
export function parseTestCases(json: string): TestCase[] {
  return JSON.parse(json) as TestCase[];
}
