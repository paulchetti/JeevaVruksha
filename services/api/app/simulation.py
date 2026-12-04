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
        patient={
            "name": "Robert Hayes",
            "age": "58",
            "chief_complaint": "Collapsed in the emergency room",
            "story": "Robert was brought to the emergency department by a colleague after suddenly collapsing at work. The colleague reports that he complained of feeling unwell and sweaty shortly beforehand.\n\nHe cannot provide a history at present. His colleague knows that Robert has smoked for many years and has hypertension, but does not know which medicines he takes or whether he has allergies. The immediate assessment findings are displayed separately for the learner.",
        },
    )


def ethan_case() -> CaseDefinition:
    return CaseDefinition(
        id="ethan-respiratory-v1",
        title="Nikhil Varma | Preventive health review",
        specialty="General medicine",
        duration_minutes=18,
        initial_vitals={"BP": "128/82", "HR": "78", "SpO2": "98%", "Temp": "36.8 C"},
        patient={
            "name": "Nikhil Varma",
            "age": "28",
            "sex": "Male",
            "chief_complaint": "Requested a preventive health review after feeling less energetic",
            "opening": "I have not been acutely unwell, doctor, but I have felt less energetic lately and wanted a health check.",
            "story": "Nikhil is a fictional 28-year-old office worker attending a preventive health review. Over the past two months he has noticed that he feels less energetic by late afternoon, but has no chest pain, breathlessness, fever, abdominal pain, or change in appetite. He has not previously had a full health screening.\n\nHe works long hours at a desk and reports that most weekdays include fried takeaway food or sugary drinks. He exercises irregularly and drinks alcohol socially on some weekends. He does not smoke, takes no regular medicines, and has no known drug allergies. A close relative was treated for high cholesterol in middle age. Consider the history, lifestyle factors and investigations that would help you form a safe, evidence-based impression.",
        },
        dialogue={
            "energy": "I mainly notice it late in the day. I can still do my usual activities and have not had fainting, fever, or weight loss.",
            "diet": "I often have fried snacks or takeaway meals during busy workdays, and I drink sweetened tea or soft drinks most days.",
            "exercise": "I used to play badminton weekly, but lately I am active only once or twice a month.",
            "family": "My father was told he had high cholesterol in his forties. I do not know of early heart attacks in the family.",
            "allerg": "I do not know of any allergies.",
            "medic": "I do not take regular medicines or supplements.",
            "smok": "I do not smoke. I drink alcohol socially, usually at weekends.",
            "past": "I have not had diabetes, high blood pressure, liver disease, or kidney disease diagnosed before.",
        },
        tests={
            "fasting-glucose": {"label": "Fasting plasma glucose", "result": "88.8 mg/dL.", "interpretation": "Within the laboratory reference interval; interpret alongside overall cardiometabolic risk."},
            "lipid-profile": {"label": "Fasting lipid profile", "result": "Total cholesterol 241.0 mg/dL; triglycerides 366.6 mg/dL; HDL cholesterol 36.8 mg/dL; LDL cholesterol 157.8 mg/dL; VLDL cholesterol 73.3 mg/dL; cholesterol/HDL ratio 6.51.", "interpretation": "This pattern requires clinical correlation, assessment of secondary contributors, lifestyle review, and appropriate follow-up under local guidance."},
            "full-blood-count": {"label": "Full blood count and ESR", "result": "Haemoglobin 15.9 g/dL; white cell count 7.90 x10^9/L; platelets 283 x10^9/L; ESR 15 mm/hr.", "interpretation": "No clear haematological explanation for the reported low energy is demonstrated in this simulated report."},
            "liver-renal-panel": {"label": "Liver, renal and metabolic panel", "result": "Total bilirubin 0.53 mg/dL; AST 32 U/L; ALT 46 U/L; creatinine 0.94 mg/dL; sodium 141 mmol/L; potassium 4.40 mmol/L; LDH 466 U/L.", "interpretation": "Most values are within or close to the laboratory intervals. Mild isolated variations should be interpreted clinically and, where appropriate, rechecked rather than diagnosed from one result alone."},
            "urinalysis": {"label": "Urinalysis", "result": "Urine sample was not received; no report is available.", "interpretation": "A missing sample is not a normal result. Decide whether repeat collection is clinically useful."},
        },
        treatment_options=["Lifestyle and dietary review", "Cardiometabolic risk assessment", "Follow-up plan", "Safety-net and escalation"],
        difficulty="Intermediate",
        setting="Preventive health clinic",
        assessment_feedback={
            "dyslipid": "Your impression recognises the abnormal lipid pattern. In the debrief, consider global cardiovascular risk, possible secondary causes, lifestyle support, repeat testing, and locally supervised follow-up.",
            "hypertriglycer": "Your impression recognises the elevated triglycerides. In the debrief, consider global cardiovascular risk, possible secondary causes, lifestyle support, repeat testing, and locally supervised follow-up.",
        },
        actions={
            "focused-history": {"label": "Take a focused lifestyle and family history", "points": 15, "critical": True},
            "risk-assessment": {"label": "Assess cardiometabolic risk factors", "points": 15, "critical": True},
            "review-tests": {"label": "Review relevant investigations", "points": 15, "requires": "focused-history"},
            "follow-up": {"label": "Discuss follow-up and safety-netting", "points": 15, "critical": True},
        },
    )


def maya_case() -> CaseDefinition:
    return CaseDefinition(
        id="maya-abdominal-v1", title="Maya Patel | Right lower abdominal pain", specialty="General surgery", duration_minutes=20,
        initial_vitals={"BP": "112/70", "HR": "98", "SpO2": "99%", "Temp": "37.8 C"},
        patient={
            "name": "Maya Patel", "age": "21", "sex": "Female", "chief_complaint": "Right lower abdominal pain since yesterday", "opening": "Hello doctor. The pain started near my belly button yesterday and now it feels worse on the lower right side.",
            "story": "Maya is a 21-year-old student who attends the emergency assessment unit with abdominal pain that began yesterday. It started close to her umbilicus and has become more uncomfortable on the lower right side. Walking and coughing make it worse. This morning she felt nauseated and vomited once.\n\nShe takes no regular medicines and has no medication allergies. Her last menstrual period was around two weeks ago and was usual for her. She has not mentioned previous abdominal surgery. Record the findings you consider important before deciding on investigations.",
        },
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
            "pain", "vomit", "period", "energy", "diet", "exercise", "family", "chest",
            "wheez", "breath", "cough", "fever", "allerg", "medic", "smok", "travel", "past",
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
