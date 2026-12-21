import uuid
from dataclasses import dataclass, field 
from datetime import date 
from pydantic import BaseModel, Field

TASK_TYPES = ["homework", "project", "exam"]
STATUSES = ["todo", "done"]
PRIORITY_LEVELS = ["high", "medium", "low"]
BLOCK_MINUTES = 30
MIN_DIFFICULTY, MAX_DIFFICULTY = 1, 5
MIN_MANUAL_BOOST, MAX_MANUAL_BOOST = -3, 3
MIN_POINTS, MAX_POINTS = 1, 10
TYPE_FIELDS = {
    "homework" : 
    {
        "number" : int,
        "link" : str,
        "submission_platform" : str,
        "soft_deadline" : str,
        "hard_deadline" : str,
        "penalty_hard_deadline_per_day" : str,
    },

    "project" :
    {
        "classmates" : list,
        "etape" : list,
        "presentation_date" : str,
    },

    "exam" :
    {
        "room" : str,
        "start_hour" : str,
        "format" : str,
        "allowed_materials": str,
        "min_grade_to_pass" : float,
    }

}
CHECKLIST_LABELS = {
    "homework" : "Cerinte",
    "project" : "Functionalitati",
    "exam" : "Capitole",
}

def generate_template(task_type: str) -> dict:
    if task_type not in TYPE_FIELDS:
        raise ValueError(f"Tip necunoscut: {task_type}")
    d = {}
    for (tip, valoare) in TYPE_FIELDS[task_type].items():
        d[tip] = valoare()
    return d

def new_id():
    return uuid.uuid4().hex[:8]

@dataclass
class CheckListItem:
    name : str
    done : bool = False
    minutes : int = 0
    id : str = field(default_factory = new_id)


class Task(BaseModel):
    title: str
    subject: str
    task_type: str
    deadline: date
    points: float = Field(ge=MIN_POINTS,le=MAX_POINTS)
    difficulty: int = Field(ge=MIN_DIFFICULTY,le=MAX_DIFFICULTY)
    remaining_minutes: int 
    status: str = "todo"
    manual_boost : int = Field(ge=MIN_MANUAL_BOOST,le=MAX_MANUAL_BOOST) 
    pinned_level : str | None = None
    id : str = Field(default_factory = new_id)
    details: dict = Field(default_factory = dict)
    checklist: list[CheckListItem] = Field(default_factory = list)
    @property
    def is_done(self) -> bool:
        return self.status == "done"

# serializare / deserializare folosind model_dump_json() sau model_validate_json()
# atentie la ordinea din constructor!
# testare : t = Task(title = "titlu",subject = "subiect",task_type = "examen",deadline = date(2027,1,10),points = 1.5,difficulty = 4,remaining_minutes = 180,manual_boost=0)
# back = Task.model_validate_json(t.model_dump_json())
# back == t -> TRUE