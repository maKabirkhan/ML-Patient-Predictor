from pydantic import BaseModel, model_validator, computed_field
from typing import Dict, List, Optional

class Person(BaseModel):
    name: str
    age: int
    weight: Optional[float] = None
    height: float = None
    allergies: List[str] = None
    contact_details: Dict[str, str]

    @model_validator(mode='after')
    def validate_patient(self):
        if self.age > 60 and 'emergency' not in self.contact_details:
            raise ValueError("Patients older than 60 must have emergency contact in contact details")
        return self

    @computed_field
    @property
    def compute_bmi(self) -> float:
        bmi = self.weight / (self.height**2)
        return bmi
    
def insert_patient(patient: Person):
    print(patient.name)
    print(patient.age)
    print(patient.contact_details)
    print(patient.compute_bmi)

person_info = {'name': 'Kabir', 'age': '30', 'height': 1.72, 'weight': 75.2, 'contact_details': {'phone': '0912343434'}}

person = Person(**person_info)

# insert_patient(person)

qw = person.model_dump(exclude_unset=True, )
print(qw)