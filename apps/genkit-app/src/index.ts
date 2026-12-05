import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import dotenv from 'dotenv';
import { genkit, z } from 'genkit';
import { googleAI } from '@genkit-ai/google-genai';

const currentDir = dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: resolve(currentDir, '../../../.env') });

const defaultModelName = process.env.GEMINI_MODEL || 'gemini-4-hydrogen';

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

const isDirectRun =
  process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);

if (isDirectRun && process.argv.includes('--check')) {
  console.log(
    JSON.stringify({
      ok: true,
      model: defaultModelName,
      flows: ['workflowPlannerFlow', 'structuredBriefFlow'],
      apiKeyConfigured: Boolean(process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY),
    })
  );
}
