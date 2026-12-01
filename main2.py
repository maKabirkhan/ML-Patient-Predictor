from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, computed_field
from typing import Dict, List, Optional, Literal, Annotated
import json
from fastapi.responses import JSONResponse

app = FastAPI()

class Patient(BaseModel):
    id: Annotated[ str, Field(..., description="Unique id of the patient", example=['P001'])]
    name: Annotated[str, Field(..., description="Name of the patient", example="Ali")]
    city: Annotated[str, Field(..., description="City of the patient", example="Karachi")]
    age: Annotated[int, Field(..., gt = 0, lt =120, description="Age of the patient", example=30)]
    gender: Annotated[Literal['male', 'female'], Field(..., description="Gender of the patient", example="male")]
    height: Annotated[float, Field(..., gt = 0 , description="Height of the patient in meters", example=1.75)]
    weight: Annotated[float, Field(..., gt = 0 , description="Weight of the patient in kg", example=75.5)]

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight / (self.height**2), 2)
        return bmi

    @computed_field
    @property
    def verdict(self) ->str:
        if self.bmi < 18.5:
            return "underweight"
        elif 18.5 <= self.bmi < 25:
            return "normal weight"
        elif 25 <= self.bmi < 30:
            return "overweight"
        else:
            return "obese"

class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(None, description="Name of patient", example="Ali")]
    city: Annotated[Optional[str], Field(None, description="City of patient", example="Karachi")]
    age: Annotated[Optional[int], Field(None, gt=0, lt=120, description="Age of patient", example=30)]
    gender: Annotated[Optional[Literal['male', 'female']], Field(None, description="Gender of patient", example="male")]
    height: Annotated[Optional[float], Field(None, gt=0, description="Height of patient in meters", example=1.75)]
    weight: Annotated[Optional[float], Field(None, gt=0, description="Weight of patient in kg", example=75.5)]


def load_data():
    with open("patients.json", "r") as f:
        data = json.load(f)

    return data

def save_data(data):
    with open("patients.json", "w") as f:
        json.dump(data, f)

@app.post("/add")
def add_patient(patient: Patient):
    data = load_data()

    if patient.id in data:
        raise HTTPException(status_code=400, detail="Patient with this id already exists")

    data[patient.id] = patient.model_dump(exclude=["id"])

    save_data(data)

    return JSONResponse(status_code=201, content={"message": "Patient added successfully", "patient": patient.model_dump()})



@app.put("/update/{patient_id}")
def update_patient(patient_id: str, patient_update: PatientUpdate):
    data = load_data()
    
    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    existing_patient_data = data[patient_id]

    patient_data = patient_update.model_dump(exclude_unset=True)

    for key, value in patient_data.items():
        existing_patient_data[key] = value

    existing_patient_data['id'] = patient_id

    patient_pydantic = Patient(**existing_patient_data)

    existing_patient_data = patient_pydantic.model_dump(exclude='id')

    data[patient_id] = existing_patient_data

    save_data(data)
    return JSONResponse(status_code=200, content={"message": "Patient updated successfully", "patient": existing_patient_data})


@app.delete("/delete/{patient_id}")
def delete_patient(patient_id: str):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="patient not found")

    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code=200, content={"message", "Patient deleted successfully"})
