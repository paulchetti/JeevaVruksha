from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass(frozen=True)
class CaseDefinition:
    id: str
    title: str
    specialty: str
    duration_minutes: int
    initial_vitals: dict[str, str]
    actions: dict[str, dict]
    patient: dict[str, str] = field(default_factory=dict)
    dialogue: dict[str, str] = field(default_factory=dict)
    tests: dict[str, dict[str, str]] = field(default_factory=dict)
    treatment_options: list[str] = field(default_factory=list)
    difficulty: str = "Intermediate"
    setting: str = "Outpatient clinic"
    assessment_feedback: dict[str, str] = field(default_factory=dict)


def cardiac_arrest_case() -> CaseDefinition:
    return CaseDefinition(
        id="adult-cardiac-arrest-v1",
        title="Adult cardiac arrest in emergency room",
        specialty="Emergency medicine",
        duration_minutes=12,
        initial_vitals={"BP": "Not recordable", "HR": "0", "SpO2": "72%", "Rhythm": "VF"},
        actions={
            "call-code": {"label": "Call resuscitation team", "points": 10, "critical": True},
            "start-cpr": {"label": "Start high quality CPR", "points": 30, "critical": True},
            "attach-defib": {"label": "Attach defibrillator", "points": 15, "critical": True},
            "defibrillate": {"label": "Deliver shock for VF", "points": 25, "critical": True, "requires": "attach-defib"},
            "give-epinephrine": {"label": "Administer epinephrine", "points": 10, "requires": "start-cpr"},
            "order-ecg": {"label": "Order ECG", "points": -5, "unsafe": "ECG order delays immediate resuscitation"},
        },
        patient={"name": "Unresponsive adult", "age": "58", "chief_complaint": "Collapsed in the emergency room"},
    )


def ethan_case() -> CaseDefinition:
    return CaseDefinition(
        id="ethan-respiratory-v1",
        title="Ethan Cole | Fever and shortness of breath",
        specialty="General medicine",
        duration_minutes=18,
        initial_vitals={"BP": "118/74", "HR": "104", "SpO2": "94%", "Temp": "38.3 C"},
        patient={"name": "Ethan Cole", "age": "24", "chief_complaint": "Fever, cough and breathlessness for 3 days", "opening": "Hi doctor. I have felt feverish for a few days and I am getting short of breath when I walk."},
        dialogue={
            "cough": "The cough is mostly dry. It started around three days ago and has become more frequent.",
            "breath": "I notice the breathlessness most when I climb stairs. I can still speak in full sentences, but I need to pause.",
            "fever": "I felt hot and shivery last night. I have not measured my temperature at home.",
            "chest": "I have a mild ache when I cough, but no crushing pain, pressure, or pain spreading to my arm or jaw.",
            "wheez": "I have not noticed any wheezing or a whistling sound when I breathe.",
            "allerg": "I do not know of any allergies.",
            "medic": "I do not take regular medicines. I took paracetamol this morning.",
            "smok": "I do not smoke. My flatmate has had a cold recently.",
            "travel": "I have not travelled recently and I have not been around anyone known to have tuberculosis.",
            "past": "I have not had asthma, pneumonia, or any previous hospital admissions.",
        },
        tests={
            "full-blood-count": {"label": "Full blood count", "result": "White cell count 13.2 x10^9/L; neutrophils raised.", "interpretation": "Supports an acute inflammatory or infective process."},
            "chest-xray": {"label": "Chest radiograph", "result": "Right lower-zone patchy air-space opacity.", "interpretation": "A focal infective consolidation is present."},
            "crp": {"label": "C-reactive protein", "result": "CRP 86 mg/L.", "interpretation": "Inflammatory marker is elevated."},
            "pulse-oximetry": {"label": "Repeat pulse oximetry", "result": "SpO2 94% on room air at rest.", "interpretation": "Requires clinical context and escalation assessment."},
        },
        treatment_options=["Supportive care and hydration", "Oxygen assessment", "Antimicrobial plan", "Safety-net and follow-up"],
        difficulty="Intermediate",
        setting="Acute medical clinic",
        assessment_feedback={"pneumonia": "Your assessment is consistent with the case evidence. Review severity, local policy, and safety-netting in the debrief."},
        actions={
            "assess-airway": {"label": "Perform initial ABC assessment", "points": 20, "critical": True},
            "focused-history": {"label": "Take a focused respiratory history", "points": 15, "critical": True},
            "examine-chest": {"label": "Perform respiratory examination", "points": 15, "critical": True},
            "order-cxr": {"label": "Order chest radiograph", "points": 10, "requires": "examine-chest"},
            "order-bloods": {"label": "Order baseline blood tests", "points": 10, "requires": "focused-history"},
            "safety-net": {"label": "Discuss escalation and safety-netting", "points": 15, "critical": True},
        },
    )


def maya_case() -> CaseDefinition:
    return CaseDefinition(
        id="maya-abdominal-v1", title="Maya Patel | Right lower abdominal pain", specialty="General surgery", duration_minutes=20,
        initial_vitals={"BP": "112/70", "HR": "98", "SpO2": "99%", "Temp": "37.8 C"},
        patient={"name": "Maya Patel", "age": "21", "sex": "Female", "chief_complaint": "Right lower abdominal pain since yesterday", "opening": "Hello doctor. The pain started near my belly button yesterday and now it feels worse on the lower right side."},
        dialogue={"pain": "It began around my belly button and moved to the lower right side. Walking and coughing make it worse.", "vomit": "I felt nauseated and vomited once this morning.", "period": "My last period was about two weeks ago and it was normal for me.", "allerg": "I do not have any medication allergies.", "medic": "I do not take any regular medicines."},
        tests={"fbc": {"label": "Full blood count", "result": "White cell count 12.8 x10^9/L with neutrophilia.", "interpretation": "Inflammatory markers require correlation with examination."}, "pregnancy": {"label": "Pregnancy test", "result": "Negative.", "interpretation": "Pregnancy-related causes are less likely in this scenario."}, "ultrasound": {"label": "Abdominal ultrasound", "result": "Non-compressible tubular structure in right iliac fossa.", "interpretation": "Findings require urgent surgical correlation."}},
        treatment_options=["Analgesia plan", "Fluid assessment", "Surgical referral", "Safety-net and escalation"], difficulty="Intermediate", setting="Emergency assessment unit", assessment_feedback={"appendic": "Your working diagnosis aligns with the simulated history and test pattern. Escalate appropriately in the debrief."},
        actions={"assess-abc": {"label": "Perform initial assessment", "points": 15, "critical": True}, "focused-exam": {"label": "Perform focused abdominal examination", "points": 20, "critical": True}, "pregnancy-test": {"label": "Check pregnancy status", "points": 10, "critical": True}, "surgical-review": {"label": "Escalate for surgical review", "points": 20, "critical": True}},
    )


def demo_cases() -> list[CaseDefinition]:
    return [ethan_case(), maya_case(), cardiac_arrest_case()]


def demo_case(case_id: str) -> CaseDefinition | None:
    return next((case for case in demo_cases() if case.id == case_id), None)


@dataclass
class Action:
    action_id: str
    reasoning: str | None = None


@dataclass
class CaseSession:
    id: str
    tenant_id: str
    user_id: str
    case: CaseDefinition
    started_at: datetime
    completed_actions: list[str] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    score: int = 0
    status: str = "in_progress"
    responses_by_idempotency_key: dict[str, dict] = field(default_factory=dict)
    conversation: list[dict] = field(default_factory=list)
    ordered_tests: list[str] = field(default_factory=list)
    treatment_plan: list[str] = field(default_factory=list)
    assessment_feedback: str | None = None

    @classmethod
    def new(cls, case: CaseDefinition, tenant_id: str, user_id: str) -> "CaseSession":
        session = cls(
            id=str(uuid4()),
            tenant_id=tenant_id,
            user_id=user_id,
            case=case,
            started_at=datetime.now(timezone.utc),
        )
        opening = case.patient.get("opening")
        if opening:
            session.conversation.append({"speaker": "patient", "text": opening, "at": datetime.now(timezone.utc).isoformat()})
        return session

    def respond(self, question: str) -> dict:
        normalized = question.lower()
        response_order = [
            "pain", "vomit", "period", "chest", "wheez", "breath", "cough", "fever", "allerg",
            "medic", "smok", "travel", "past",
        ]
        replies = [
            self.case.dialogue[keyword]
            for keyword in response_order
            if keyword in normalized and keyword in self.case.dialogue
        ]
        reply = " ".join(replies) if replies else (
            "I am not sure what else is relevant, doctor. Could you ask me a little more specifically?"
        )
        now = datetime.now(timezone.utc).isoformat()
        self.conversation.extend([
            {"speaker": "student", "text": question, "at": now},
            {"speaker": "patient", "text": reply, "at": datetime.now(timezone.utc).isoformat()},
        ])
        return {**self.public_state(), "message": "Patient response recorded."}

    def order_test(self, test_id: str) -> dict:
        test = self.case.tests.get(test_id)
        if test is None:
            return {**self.public_state(), "message": "This investigation is unavailable in this simulation."}
        if test_id not in self.ordered_tests:
            self.ordered_tests.append(test_id)
        return {**self.public_state(), "message": f"{test['label']} result is now available."}

    def submit_assessment(self, diagnosis: str, plan: str) -> dict:
        normalized = diagnosis.lower()
        feedback = next((message for key, message in self.case.assessment_feedback.items() if key in normalized), None)
        if feedback is None:
            feedback = "Your assessment has been recorded. Compare it with the case evidence during the debrief."
        self.assessment_feedback = feedback
        return {**self.public_state(), "message": "Final assessment submitted."}

    def apply(self, action: Action, idempotency_key: str | None = None) -> dict:
        if idempotency_key and idempotency_key in self.responses_by_idempotency_key:
            return self.responses_by_idempotency_key[idempotency_key].copy()

        response: dict
        definition = self.case.actions.get(action.action_id)
        if not definition:
            response = {**self.public_state(), "message": "Action is unavailable in this case."}
        elif action.action_id in self.completed_actions:
            response = {**self.public_state(), "message": "Action already recorded."}
        else:
            prerequisite = definition.get("requires")
            if prerequisite and prerequisite not in self.completed_actions:
                response = {
                    **self.public_state(),
                    "message": f"Complete {self.case.actions[prerequisite]['label']} first.",
                }
            else:
                self.completed_actions.append(action.action_id)
                self.score = max(0, self.score + definition["points"])
                event = {
                    "action": definition["label"],
                    "at": datetime.now(timezone.utc).isoformat(),
                    "reasoning": action.reasoning,
                }
                self.events.append(event)
                message = definition.get("unsafe") or (
                    "Action recorded. Reassess the patient and continue resuscitation."
                )
                response = {**self.public_state(), "message": message}

        if idempotency_key:
            self.responses_by_idempotency_key[idempotency_key] = response.copy()
        return response

    def complete(self) -> dict:
        self.status = "completed"
        state = {
            **self.public_state(),
            "message": "Attempt completed. Review the critical actions missed in your debrief.",
        }
        return state

    def public_state(self) -> dict:
        critical = [key for key, item in self.case.actions.items() if item.get("critical")]
        missed = [self.case.actions[key]["label"] for key in critical if key not in self.completed_actions]
        state = {
            "attempt_id": self.id,
            "case": {"id": self.case.id, "title": self.case.title, "duration_minutes": self.case.duration_minutes},
            "patient": self.case.patient,
            "conversation": self.conversation,
            "tests": [{"id": key, **value, "ordered": key in self.ordered_tests} for key, value in self.case.tests.items()],
            "treatment_options": self.case.treatment_options,
            "difficulty": self.case.difficulty,
            "setting": self.case.setting,
            "vitals": self.case.initial_vitals,
            "actions": [{"id": key, "label": item["label"]} for key, item in self.case.actions.items()],
            "completed_actions": self.completed_actions.copy(),
            "timeline": self.events,
            "score": self.score,
            "status": self.status,
            "missed_critical_actions": missed,
            "educational_use_only": True,
        }
        if self.assessment_feedback:
            state["assessment_feedback"] = self.assessment_feedback
        return state
