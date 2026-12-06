"""Gemini 4 Loop Set: Plan (Neon) -> Parallel Workers (Hydrogen) -> Deep Job (Carbon) -> Verify/Revise (Neon)."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Literal

from pydantic import BaseModel, Field

from hub.config import generate_text_or_structured, get_loop_models


class LoopModels(BaseModel):
    """Model triad used across the Gemini 4 Loop Set."""

    planner: str
    worker: str
    deep: str
    verifier: str


class WorkerTask(BaseModel):
    """Scoped subtask assigned to a parallel Hydrogen worker."""

    worker_id: str = Field(description="Short identifier such as 'Worker A' or 'Worker B'.")
    title: str = Field(description="Concise title of the subtask.")
    instructions: str = Field(description="Actionable execution instructions for this worker.")
    acceptance_criteria: list[str] = Field(description="Checkable criteria the verifier will test.")


class LoopPlan(BaseModel):
    """Execution plan emitted by the Neon planner."""

    goal: str = Field(description="Restated end goal for the task.")
    worker_tasks: list[WorkerTask] = Field(description="Scoped subtasks to execute in parallel.")
    deep_job_brief: str = Field(description="Heavy-lifting synthesis brief for the Carbon specialist.")
    global_acceptance_criteria: list[str] = Field(description="Overall criteria for final completion.")


class WorkerOutput(BaseModel):
    """Structured deliverable returned by a single Hydrogen worker."""

    summary: str = Field(description="Concise summary of what was produced.")
    deliverable: str = Field(description="Detailed artifact, code, analysis, or output.")
    confidence: float = Field(description="Self-assessed confidence between 0.0 and 1.0.")


class WorkerResult(BaseModel):
    """Tracked worker result including attempt count and interaction ID."""

    worker_id: str
    title: str
    summary: str
    deliverable: str
    confidence: float
    interaction_id: str | None = None
    attempt: int = 1


class DeepJobOutput(BaseModel):
    """Heavy-lifting synthesis produced by the Carbon specialist."""

    synthesis: str = Field(description="Integrated synthesis across all worker deliverables.")
    core_solution: str = Field(description="Deep technical or analytical core solution.")
    assumptions_and_risks: list[str] = Field(description="Key assumptions, edge cases, or risks.")


class StepCheck(BaseModel):
    """Pass/fail check for an individual worker or deep job step."""

    step_id: str = Field(description="Worker ID (e.g., 'Worker B') or 'Deep Job'.")
    passed: bool = Field(description="True if this step satisfies all acceptance criteria.")
    feedback: str = Field(description="Specific pass rationale or concrete fix instructions if failed.")


class VerificationReport(BaseModel):
    """Verification verdict emitted by the Neon verifier."""

    passed: bool = Field(description="True only when every step and global criterion passes.")
    step_checks: list[StepCheck] = Field(description="Check results per worker and deep job.")
    failed_worker_ids: list[str] = Field(
        default_factory=list,
        description="Exact worker_ids that failed and must be revised.",
    )
    needs_deep_job_revision: bool = Field(
        default=False,
        description="True if the Carbon deep job itself must be revised.",
    )
    revision_instructions: str = Field(
        default="",
        description="Actionable instructions for the next revision round.",
    )


class FinalLoopAnswer(BaseModel):
    """Clean, structured final answer returned after verification."""

    executive_summary: str = Field(description="Concise executive summary of the verified solution.")
    final_answer: str = Field(description="Complete, structured answer for the user.")
    deliverables: list[str] = Field(description="Key verified deliverables produced by the loop.")
    verification_notes: list[str] = Field(description="Verification outcomes and revision highlights.")


class LoopIterationTrace(BaseModel):
    """Audit trace for a single execute-deep-verify iteration."""

    iteration: int
    workers_executed: list[str]
    deep_job_interaction_id: str | None
    verify_interaction_id: str | None
    passed: bool
    step_checks: list[StepCheck]


class LoopResult(BaseModel):
    """Complete output and thread trace from a Gemini 4 Loop Set run."""

    status: Literal["verified", "max_iterations_reached"]
    task: str
    models: LoopModels
    thread_id: str | None
    interaction_chain: list[str]
    iterations_run: int
    plan: LoopPlan
    worker_results: dict[str, WorkerResult]
    deep_job: DeepJobOutput
    verification: VerificationReport
    answer: FinalLoopAnswer
    trace: list[LoopIterationTrace]


RunnerCallable = Callable[..., dict[str, Any]]
EventCallback = Callable[[str, dict[str, Any]], None]


class GeminiLoopEngine:
    """Orchestrates Plan -> Parallel Workers -> Deep Job -> Verify/Revise -> Answer on one stored thread."""

    def __init__(
        self,
        models: LoopModels | None = None,
        max_iterations: int = 3,
        max_workers: int = 4,
        use_search: bool = False,
        runner: RunnerCallable | None = None,
        on_event: EventCallback | None = None,
    ) -> None:
        if max_iterations < 1:
            raise ValueError("max_iterations must be at least 1")
        if max_workers < 1:
            raise ValueError("max_workers must be at least 1")

        self.models = models or LoopModels(**get_loop_models())
        self.max_iterations = max_iterations
        self.max_workers = max_workers
        self.use_search = use_search
        self._runner = runner or generate_text_or_structured
        self._on_event = on_event

    def _emit(self, event: str, **payload: Any) -> None:
        if self._on_event is not None:
            self._on_event(event, payload)

    def _call_stage(
        self,
        *,
        prompt: str,
        model_id: str,
        schema: type[BaseModel],
        previous_interaction_id: str | None,
        system_instruction: str,
    ) -> tuple[Any, str | None]:
        response = self._runner(
            prompt=prompt,
            model_id=model_id,
            schema=schema,
            use_search=self.use_search,
            previous_interaction_id=previous_interaction_id,
            store=True,
            system_instruction=system_instruction,
        )
        raw_data = response.get("data")
        if isinstance(raw_data, schema):
            parsed = raw_data
        elif isinstance(raw_data, dict):
            parsed = schema.model_validate(raw_data)
        else:
            parsed = schema.model_validate_json(response.get("text") or "{}")
        return parsed, response.get("interaction_id")

    def _run_workers_parallel(
        self,
        tasks: list[WorkerTask],
        thread_head_id: str | None,
        feedback_by_worker: dict[str, str],
        existing_results: dict[str, WorkerResult],
    ) -> dict[str, WorkerResult]:
        if not tasks:
            return existing_results

        def run_one(task: WorkerTask) -> WorkerResult:
            prior = existing_results.get(task.worker_id)
            attempt = (prior.attempt + 1) if prior else 1
            feedback = feedback_by_worker.get(task.worker_id, "")
            revision_block = (
                f"\n\nVerifier feedback to fix on attempt {attempt}:\n{feedback}\n"
                f"Previous deliverable:\n{prior.deliverable if prior else ''}"
                if feedback
                else ""
            )
            prompt = (
                f"Execute your assigned subtask '{task.worker_id}: {task.title}'.\n"
                f"Instructions:\n{task.instructions}\n\n"
                f"Acceptance criteria:\n- " + "\n- ".join(task.acceptance_criteria) + revision_block
            )
            output, interaction_id = self._call_stage(
                prompt=prompt,
                model_id=self.models.worker,
                schema=WorkerOutput,
                previous_interaction_id=thread_head_id,
                system_instruction=(
                    f"You are {task.worker_id} (Hydrogen parallel builder). "
                    "Produce concrete, verifiable work that satisfies every criterion."
                ),
            )
            return WorkerResult(
                worker_id=task.worker_id,
                title=task.title,
                summary=output.summary,
                deliverable=output.deliverable,
                confidence=output.confidence,
                interaction_id=interaction_id,
                attempt=attempt,
            )

        updated = dict(existing_results)
        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(tasks))) as pool:
            futures = {pool.submit(run_one, task): task.worker_id for task in tasks}
            for future in as_completed(futures):
                result = future.result()
                updated[result.worker_id] = result
                self._emit(
                    "worker_done",
                    worker_id=result.worker_id,
                    attempt=result.attempt,
                    interaction_id=result.interaction_id,
                )
        return updated

    def run(self, task: str) -> LoopResult:
        """Execute the full Gemini 4 Loop Set on one stored thread until verified or capped."""
        interaction_chain: list[str] = []
        thread_head_id: str | None = None

        self._emit("plan_start", model=self.models.planner, task=task)
        plan, plan_id = self._call_stage(
            prompt=(
                "Break the following task into scoped parallel worker tasks (e.g., Worker A, Worker B, ...), "
                "a deep-job synthesis brief for the specialist, and clear acceptance criteria.\n\n"
                f"Task: {task}"
            ),
            model_id=self.models.planner,
            schema=LoopPlan,
            previous_interaction_id=None,
            system_instruction=(
                "You are the Neon Planner. Decompose the task cleanly so parallel Hydrogen workers "
                "can build independently and the Carbon specialist can perform deep synthesis."
            ),
        )
        if plan_id:
            thread_head_id = plan_id
            interaction_chain.append(plan_id)
        self._emit(
            "plan_done",
            interaction_id=plan_id,
            worker_ids=[w.worker_id for w in plan.worker_tasks],
        )

        worker_results: dict[str, WorkerResult] = {}
        feedback_by_worker: dict[str, str] = {}
        tasks_to_run = list(plan.worker_tasks)
        trace: list[LoopIterationTrace] = []
        deep_job: DeepJobOutput | None = None
        verification: VerificationReport | None = None

        for iteration in range(1, self.max_iterations + 1):
            if tasks_to_run:
                self._emit(
                    "workers_start",
                    iteration=iteration,
                    model=self.models.worker,
                    worker_ids=[t.worker_id for t in tasks_to_run],
                )
                worker_results = self._run_workers_parallel(
                    tasks=tasks_to_run,
                    thread_head_id=thread_head_id,
                    feedback_by_worker=feedback_by_worker,
                    existing_results=worker_results,
                )

            deliverables_block = "\n\n".join(
                f"### {wr.worker_id} ({wr.title}, attempt {wr.attempt})\n"
                f"Summary: {wr.summary}\nDeliverable:\n{wr.deliverable}"
                for wr in (worker_results[t.worker_id] for t in plan.worker_tasks if t.worker_id in worker_results)
            )
            revision_note = (
                f"\n\nAddress verifier revision instructions:\n{verification.revision_instructions}"
                if verification is not None and not verification.passed and verification.revision_instructions
                else ""
            )

            self._emit("deep_job_start", iteration=iteration, model=self.models.deep)
            deep_job, deep_id = self._call_stage(
                prompt=(
                    f"Deep Job Brief:\n{plan.deep_job_brief}\n\n"
                    f"Parallel Worker Outputs:\n{deliverables_block}{revision_note}"
                ),
                model_id=self.models.deep,
                schema=DeepJobOutput,
                previous_interaction_id=thread_head_id,
                system_instruction=(
                    "You are the Carbon Deep-Job Specialist. Perform heavy-lifting reasoning, "
                    "resolve conflicts across worker outputs, and produce a cohesive core solution."
                ),
            )
            if deep_id:
                thread_head_id = deep_id
                interaction_chain.append(deep_id)
            self._emit("deep_job_done", iteration=iteration, interaction_id=deep_id)

            self._emit("verify_start", iteration=iteration, model=self.models.verifier)
            verification, verify_id = self._call_stage(
                prompt=(
                    "Verify every worker output and the Carbon deep job against the acceptance criteria.\n"
                    f"Global criteria:\n- " + "\n- ".join(plan.global_acceptance_criteria) + "\n\n"
                    f"Worker Outputs:\n{deliverables_block}\n\n"
                    f"Deep Job Core Solution:\n{deep_job.core_solution}\n"
                    f"Synthesis:\n{deep_job.synthesis}"
                ),
                model_id=self.models.verifier,
                schema=VerificationReport,
                previous_interaction_id=thread_head_id,
                system_instruction=(
                    "You are the Neon Verifier. Check every step rigorously. "
                    "If anything fails, set passed=false, list exact failed_worker_ids, "
                    "and give concrete revision_instructions."
                ),
            )
            if verify_id:
                thread_head_id = verify_id
                interaction_chain.append(verify_id)

            trace.append(
                LoopIterationTrace(
                    iteration=iteration,
                    workers_executed=[t.worker_id for t in tasks_to_run],
                    deep_job_interaction_id=deep_id,
                    verify_interaction_id=verify_id,
                    passed=verification.passed,
                    step_checks=verification.step_checks,
                )
            )
            self._emit(
                "verify_done",
                iteration=iteration,
                passed=verification.passed,
                step_checks=[c.model_dump() for c in verification.step_checks],
                failed_worker_ids=verification.failed_worker_ids,
            )

            if verification.passed:
                break

            failed_ids = set(verification.failed_worker_ids)
            feedback_by_worker = {
                check.step_id: check.feedback
                for check in verification.step_checks
                if not check.passed and check.step_id in failed_ids
            }
            for fid in failed_ids:
                if fid not in feedback_by_worker and verification.revision_instructions:
                    feedback_by_worker[fid] = verification.revision_instructions
            tasks_to_run = [t for t in plan.worker_tasks if t.worker_id in failed_ids]

        assert deep_job is not None and verification is not None

        self._emit("answer_start", model=self.models.planner)
        answer, answer_id = self._call_stage(
            prompt=(
                f"Synthesize the final clean, structured answer for the user.\n"
                f"Original task: {task}\n"
                f"Verification passed: {verification.passed} (iterations: {len(trace)})\n"
                f"Core solution:\n{deep_job.core_solution}"
            ),
            model_id=self.models.planner,
            schema=FinalLoopAnswer,
            previous_interaction_id=thread_head_id,
            system_instruction=(
                "You are the Neon Synthesizer. Present a clear, accurate, structured final answer "
                "grounded strictly in the verified outputs from this thread."
            ),
        )
        if answer_id:
            thread_head_id = answer_id
            interaction_chain.append(answer_id)
        self._emit("answer_done", interaction_id=answer_id, thread_id=thread_head_id)

        status: Literal["verified", "max_iterations_reached"] = (
            "verified" if verification.passed else "max_iterations_reached"
        )
        return LoopResult(
            status=status,
            task=task,
            models=self.models,
            thread_id=thread_head_id,
            interaction_chain=interaction_chain,
            iterations_run=len(trace),
            plan=plan,
            worker_results=worker_results,
            deep_job=deep_job,
            verification=verification,
            answer=answer,
            trace=trace,
        )


def build_demo_runner() -> RunnerCallable:
    """Create a zero-key deterministic runner demonstrating a 2-round verify/revise loop."""
    lock = threading.Lock()
    counter = 0
    verify_round = 0

    def demo_runner(
        *,
        prompt: str,
        model_id: str,
        schema: type[BaseModel],
        use_search: bool,
        previous_interaction_id: str | None,
        store: bool,
        system_instruction: str,
    ) -> dict[str, Any]:
        nonlocal counter, verify_round
        with lock:
            counter += 1
            interaction_id = f"demo-ix-{counter}"
            if schema is VerificationReport:
                verify_round += 1
                current_round = verify_round
            else:
                current_round = verify_round

        if schema is LoopPlan:
            data = LoopPlan(
                goal="Deliver a verified, production-ready solution via the Gemini 4 Loop Set",
                worker_tasks=[
                    WorkerTask(
                        worker_id="Worker A",
                        title="Core Architecture & Interfaces",
                        instructions="Define clean modular components, typed schemas, and API boundaries.",
                        acceptance_criteria=["Clear module boundaries", "Typed input/output schemas"],
                    ),
                    WorkerTask(
                        worker_id="Worker B",
                        title="Tests, Edge Cases & Security",
                        instructions="Design negative test cases, failure handling, and credential checks.",
                        acceptance_criteria=["Covers negative cases", "No hardcoded secrets"],
                    ),
                ],
                deep_job_brief="Synthesize Worker A and Worker B deliverables into a cohesive implementation.",
                global_acceptance_criteria=[
                    "Architecture and tests align",
                    "All security and failure checks pass",
                ],
            ).model_dump()
        elif schema is WorkerOutput:
            is_worker_b = "Worker B" in prompt
            is_revision = "Verifier feedback to fix" in prompt
            if is_worker_b and is_revision:
                data = WorkerOutput(
                    summary="Revised test & security suite with negative cases and env guards.",
                    deliverable="Added 401/422 failure tests, rate-limit backoff, and secret-free env validation.",
                    confidence=0.96,
                ).model_dump()
            elif is_worker_b:
                data = WorkerOutput(
                    summary="Initial happy-path test checklist.",
                    deliverable="Happy-path smoke test outline (missing negative edge cases).",
                    confidence=0.72,
                ).model_dump()
            else:
                data = WorkerOutput(
                    summary="Designed modular architecture and Pydantic v2 contracts.",
                    deliverable="Typed service layer, clean router boundaries, and structured JSON contracts.",
                    confidence=0.95,
                ).model_dump()
        elif schema is DeepJobOutput:
            is_round_two = "attempt 2" in prompt
            data = DeepJobOutput(
                synthesis=(
                    "Integrated Worker A architecture with Worker B revised negative tests and security controls."
                    if is_round_two
                    else "Combined Worker A architecture with Worker B initial test outline."
                ),
                core_solution=(
                    "Production blueprint verified: typed service contracts, resilient error handling, "
                    "negative edge-case test suite, and secret-safe env configuration."
                ),
                assumptions_and_risks=[
                    "External API keys must be supplied via .env or environment variables",
                    "Verify rate limits under concurrent worker load",
                ],
            ).model_dump()
        elif schema is VerificationReport:
            if current_round == 1:
                data = VerificationReport(
                    passed=False,
                    step_checks=[
                        StepCheck(step_id="Worker A", passed=True, feedback="Typed contracts look solid."),
                        StepCheck(
                            step_id="Worker B",
                            passed=False,
                            feedback="Missing negative test cases and secret-hygiene checks.",
                        ),
                        StepCheck(step_id="Deep Job", passed=True, feedback="Synthesis structure is sound."),
                    ],
                    failed_worker_ids=["Worker B"],
                    needs_deep_job_revision=False,
                    revision_instructions="Worker B must add negative edge-case tests and env-hygiene checks.",
                ).model_dump()
            else:
                data = VerificationReport(
                    passed=True,
                    step_checks=[
                        StepCheck(step_id="Worker A", passed=True, feedback="Architecture verified."),
                        StepCheck(
                            step_id="Worker B",
                            passed=True,
                            feedback="Negative tests and secret checks now pass.",
                        ),
                        StepCheck(step_id="Deep Job", passed=True, feedback="Final synthesis verified."),
                    ],
                ).model_dump()
        elif schema is FinalLoopAnswer:
            data = FinalLoopAnswer(
                executive_summary=(
                    "Completed 2-round autonomous loop on one stored thread: "
                    "Worker B failed initial check and was revised until verified."
                ),
                final_answer=(
                    "1. Architecture (Worker A): Modular typed contracts.\n"
                    "2. Verification & Security (Worker B, revised round 2): Negative tests & env hygiene.\n"
                    "3. Synthesis (Carbon): Integrated production blueprint verified by Neon."
                ),
                deliverables=[
                    "Worker A: Typed service architecture",
                    "Worker B (attempt 2): Negative test suite & secret-hygiene controls",
                    "Carbon: Integrated core solution",
                ],
                verification_notes=[
                    "Round 1: Worker A PASS, Worker B FAIL -> triggered targeted revision",
                    "Round 2: All checks PASS -> thread verified",
                ],
            ).model_dump()
        else:
            raise ValueError(f"Unsupported schema in demo runner: {schema}")

        return {
            "model": model_id,
            "text": "",
            "data": data,
            "interaction_id": interaction_id,
        }

    return demo_runner


def run_gemini_loop(
    task: str,
    max_iterations: int = 3,
    max_workers: int = 4,
    use_search: bool = False,
    planner_model: str | None = None,
    worker_model: str | None = None,
    deep_model: str | None = None,
    demo: bool = False,
    on_event: EventCallback | None = None,
) -> dict[str, Any]:
    """Run the Gemini 4 Loop Set and return a JSON-serializable result dictionary."""
    defaults = get_loop_models()
    chosen_planner = planner_model or defaults["planner"]
    models = LoopModels(
        planner=chosen_planner,
        worker=worker_model or defaults["worker"],
        deep=deep_model or defaults["deep"],
        verifier=chosen_planner if planner_model else defaults["verifier"],
    )
    engine = GeminiLoopEngine(
        models=models,
        max_iterations=max_iterations,
        max_workers=max_workers,
        use_search=use_search,
        runner=build_demo_runner() if demo else None,
        on_event=on_event,
    )
    return engine.run(task).model_dump()
