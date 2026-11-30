from fastapi import FastAPI, Path, HTTPException, Query
import json

app = FastAPI()

def load_data():
    with open("patients.json", "r") as f:
        data = json.load(f)

    return data

@app.get("/home")

def hello():
    return {'message': 'Hello world'}

@app.get("/about")
def about():
    return {'message': 'This is about page'}

@app.get("/view")
def view():
    data = load_data()
    return data 

@app.get("/view/{patient_id}")
def view_patient(patient_id : str = Path(..., description= 'Id of patient in db', examples='P001')):
    data = load_data()
    if patient_id in data:
        return data[patient_id]

    raise HTTPException(status_code=404, detail="Patient not found")
    return {"error" : "Np patient with this id found"}

@app.get('/sort')
def sort_patients(sort_by: str = Query(..., description="sort on the basis of height, weight or bmi"), order: str = Query('asc', description="order by")):
    valid_fields = ['height', 'weight', 'bmi']
    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail="invalid request select from {valid_fields}")

    if order not in ['asc', 'desc']:
        raise HTTPException(status_code=400, detail='invalid request select between asc and desc')

    data = load_data()

    sort_order = True if order=='desc' else False
    sorted_data = sorted(data.values(), key=lambda x: x.get(sort_by, 0), reverse=sort_order)

    return sorted_data