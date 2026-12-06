import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import dotenv from 'dotenv';
import { genkit, z } from 'genkit';
import { googleAI } from '@genkit-ai/google-genai';

const currentDir = dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: resolve(currentDir, '../../../.env') });

const defaultModelName = process.env.GEMINI_MODEL || 'gemini-4-hydrogen';
const loopModels = {
  planner: process.env.GEMINI_PLANNER_MODEL || 'gemini-4-neon',
  worker: process.env.GEMINI_WORKER_MODEL || 'gemini-4-hydrogen',
  deep: process.env.GEMINI_DEEP_MODEL || 'gemini-4-carbon',
};

export const ai = genkit({
  plugins: [googleAI()],
});

const WorkflowPlanSchema = z.object({
  recommendedTools: z.array(z.string()),
  architectureSummary: z.string(),
  steps: z.array(z.string()),
});

export const workflowPlannerFlow = ai.defineFlow(
  {
    name: 'workflowPlannerFlow',
    inputSchema: z.object({
      goal: z.string().describe('Project or automation goal to plan using the Google AI stack.'),
    }),
    outputSchema: WorkflowPlanSchema,
  },
  async ({ goal }) => {
    const { output } = await ai.generate({
      model: googleAI.model(defaultModelName),
      prompt: `Map this goal to the 10-repo Google AI stack (adk-python, langextract, gemini-fullstack-langgraph-quickstart, gemini-cli, python-genai, genkit, A2A, generative-ai, agent-starter-pack, cookbook): ${goal}`,
      output: { schema: WorkflowPlanSchema },
    });
    if (!output) {
      throw new Error('Model returned empty structured output for workflowPlannerFlow.');
    }
    return output;
  }
);

const StructuredBriefSchema = z.object({
  title: z.string(),
  keyPoints: z.array(z.string()),
  nextActions: z.array(z.string()),
});

export const structuredBriefFlow = ai.defineFlow(
  {
    name: 'structuredBriefFlow',
    inputSchema: z.object({
      sourceText: z.string().describe('Raw text or notes to convert into a structured brief.'),
    }),
    outputSchema: StructuredBriefSchema,
  },
  async ({ sourceText }) => {
    const { output } = await ai.generate({
      model: googleAI.model(defaultModelName),
      prompt: `Summarize the following source text into a concise structured brief:\n\n${sourceText}`,
      output: { schema: StructuredBriefSchema },
    });
    if (!output) {
      throw new Error('Model returned empty structured output for structuredBriefFlow.');
    }
    return output;
  }
);

const LoopWorkerTaskSchema = z.object({
  workerId: z.string(),
  title: z.string(),
  instructions: z.string(),
  acceptanceCriteria: z.array(z.string()),
});

const LoopPlanSchema = z.object({
  goal: z.string(),
  workerTasks: z.array(LoopWorkerTaskSchema),
  deepJobBrief: z.string(),
  globalAcceptanceCriteria: z.array(z.string()),
});

const WorkerDeliverableSchema = z.object({
  summary: z.string(),
  deliverable: z.string(),
});

const DeepJobSchema = z.object({
  synthesis: z.string(),
  coreSolution: z.string(),
});

const VerificationSchema = z.object({
  passed: z.boolean(),
  failedWorkerIds: z.array(z.string()),
  revisionInstructions: z.string(),
});

const LoopOutputSchema = z.object({
  status: z.enum(['verified', 'max_iterations_reached']),
  iterationsRun: z.number(),
  models: z.object({
    planner: z.string(),
    worker: z.string(),
    deep: z.string(),
  }),
  finalAnswer: z.string(),
  deliverables: z.array(z.string()),
});

export const geminiLoopSetFlow = ai.defineFlow(
  {
    name: 'geminiLoopSetFlow',
    inputSchema: z.object({
      task: z.string().describe('Task to execute via Plan -> Parallel Workers -> Deep Job -> Verify/Revise.'),
      maxIterations: z.number().int().min(1).default(3),
    }),
    outputSchema: LoopOutputSchema,
  },
  async ({ task, maxIterations }) => {
    const planRes = await ai.generate({
      model: googleAI.model(loopModels.planner),
      prompt: `Break this task into scoped parallel worker tasks, a deep-job brief, and acceptance criteria:\n\n${task}`,
      output: { schema: LoopPlanSchema },
    });
    const plan = planRes.output;
    if (!plan) {
      throw new Error('Planner failed to produce a LoopPlan.');
    }

    const workerOutputs = new Map<string, { title: string; summary: string; deliverable: string }>();
    let tasksToRun = plan.workerTasks;
    let revisionNote = '';
    let deepResult: z.infer<typeof DeepJobSchema> | null = null;
    let verified = false;
    let iterationsRun = 0;

    for (let iteration = 1; iteration <= maxIterations; iteration++) {
      iterationsRun = iteration;

      if (tasksToRun.length > 0) {
        const batch = await Promise.all(
          tasksToRun.map(async (wt) => {
            const res = await ai.generate({
              model: googleAI.model(loopModels.worker),
              prompt: `Execute ${wt.workerId} (${wt.title}):\n${wt.instructions}\nCriteria: ${wt.acceptanceCriteria.join('; ')}${revisionNote ? `\nRevision feedback: ${revisionNote}` : ''}`,
              output: { schema: WorkerDeliverableSchema },
            });
            if (!res.output) {
              throw new Error(`Worker ${wt.workerId} returned empty output.`);
            }
            return { workerId: wt.workerId, title: wt.title, ...res.output };
          })
        );
        for (const item of batch) {
          workerOutputs.set(item.workerId, {
            title: item.title,
            summary: item.summary,
            deliverable: item.deliverable,
          });
        }
      }

      const combinedWorkers = Array.from(workerOutputs.entries())
        .map(([id, w]) => `## ${id}: ${w.title}\n${w.summary}\n${w.deliverable}`)
        .join('\n\n');

      const deepRes = await ai.generate({
        model: googleAI.model(loopModels.deep),
        prompt: `Deep Job Brief: ${plan.deepJobBrief}\n\nWorker Outputs:\n${combinedWorkers}${revisionNote ? `\n\nRevision Notes:\n${revisionNote}` : ''}`,
        output: { schema: DeepJobSchema },
      });
      if (!deepRes.output) {
        throw new Error('Carbon deep-job specialist returned empty output.');
      }
      deepResult = deepRes.output;

      const verifyRes = await ai.generate({
        model: googleAI.model(loopModels.planner),
        prompt: `Verify worker outputs and deep job against criteria (${plan.globalAcceptanceCriteria.join('; ')}):\n\n${combinedWorkers}\n\nCore Solution:\n${deepResult.coreSolution}`,
        output: { schema: VerificationSchema },
      });
      const check = verifyRes.output;
      if (!check) {
        throw new Error('Neon verifier returned empty output.');
      }
      if (check.passed) {
        verified = true;
        break;
      }

      const failedSet = new Set(check.failedWorkerIds);
      tasksToRun = plan.workerTasks.filter((wt) => failedSet.has(wt.workerId));
      revisionNote = check.revisionInstructions;
    }

    const finalStatus: 'verified' | 'max_iterations_reached' = verified
      ? 'verified'
      : 'max_iterations_reached';

    return {
      status: finalStatus,
      iterationsRun,
      models: loopModels,
      finalAnswer: deepResult ? deepResult.coreSolution : '',
      deliverables: Array.from(workerOutputs.values()).map((w) => w.deliverable),
    };
  }
);

const isDirectRun =
  process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);

if (isDirectRun && process.argv.includes('--check')) {
  console.log(
    JSON.stringify({
      ok: true,
      model: defaultModelName,
      loopModels,
      flows: ['workflowPlannerFlow', 'structuredBriefFlow', 'geminiLoopSetFlow'],
      apiKeyConfigured: Boolean(process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY),
    })
  );
}
