from fastapi import FastAPI
from pydantic import BaseModel, Field, computed_field
from typing import Literal, Annotated
import pickle
import re
import pandas as pd
from fastapi.responses import JSONResponse

# ---------------------------------------------------------------------------
# Load trained model
# ---------------------------------------------------------------------------
with open("model.pkl", "rb") as f:
    model = pickle.load(f)

preprocessor = model.named_steps["preprocessor"]


def _find_encoder(transformer):
    """Return an object with `categories_`, looking inside Pipelines too."""
    if hasattr(transformer, "categories_"):
        return transformer
    if hasattr(transformer, "named_steps"):
        for step in reversed(list(transformer.named_steps.values())):
            if hasattr(step, "categories_"):
                return step
    return None


def get_learned_categories() -> dict:
    """Map each categorical column name -> list of categories seen in training."""
    learned = {}
    for _, transformer, columns in preprocessor.transformers_:
        if transformer in ("drop", "passthrough"):
            continue
        encoder = _find_encoder(transformer)
        if encoder is None:
            continue
        for col, cats in zip(columns, encoder.categories_):
            learned[col] = [c.item() if hasattr(c, "item") else c for c in cats]
    return learned


LEARNED = get_learned_categories()

print("\n========== MODEL CATEGORIES ==========")
for col, cats in LEARNED.items():
    print(f"{col}: {cats}")
print("======================================\n")


def build_tier_map() -> dict:
    """
    Map our internal tier names to whatever labels the model learned.
    Matches by the digit in the label (1 / 'Tier 1' / 'tier_1' / 'tier1'),
    and falls back to sorted order if no digits are found.
    """
    internal = {"tier_1": "1", "tier_2": "2", "tier_3": "3"}
    cats = LEARNED.get("city_tier")

    if not cats:
        # Model has no city_tier encoder; keep our own labels.
        return {k: k for k in internal}

    by_digit = {}
    for c in cats:
        m = re.search(r"\d+", str(c))
        if m:
            by_digit[m.group()] = c

    if all(d in by_digit for d in internal.values()):
        return {name: by_digit[d] for name, d in internal.items()}

    # Fallback: assume sorted order is tier 1, 2, 3
    ordered = sorted(cats, key=str)
    if len(ordered) >= 3:
        return dict(zip(internal.keys(), ordered[:3]))

    raise RuntimeError(f"Cannot map city tiers onto model categories: {cats}")


TIER_MAP = build_tier_map()
print("City tier mapping in use:", TIER_MAP, "\n")

# ---------------------------------------------------------------------------
# App + city lists
# ---------------------------------------------------------------------------
app = FastAPI()

tier_1_cities = [
    "Mumbai", "Delhi", "Bangalore", "Chennai",
    "Kolkata", "Hyderabad", "Pune"
]

tier_2_cities = [
    "Jaipur", "Chandigarh", "Indore", "Lucknow", "Patna",
    "Ranchi", "Visakhapatnam", "Coimbatore", "Bhopal",
    "Nagpur", "Vadodara", "Surat", "Rajkot", "Jodhpur",
    "Raipur", "Amritsar", "Varanasi", "Agra", "Dehradun",
    "Mysore", "Jabalpur", "Guwahati", "Thiruvananthapuram",
    "Ludhiana", "Nashik", "Allahabad", "Udaipur",
    "Aurangabad", "Hubli", "Belgaum", "Salem",
    "Vijayawada", "Tiruchirappalli", "Bhavnagar",
    "Gwalior", "Dhanbad", "Bareilly", "Aligarh", "Gaya",
    "Kozhikode", "Warangal", "Kolhapur", "Bilaspur",
    "Jalandhar", "Noida", "Guntur", "Asansol", "Siliguri"
]


class UserInput(BaseModel):

    age: Annotated[int, Field(gt=0, lt=120, description="Age of the patient")]
    gender: Literal["male", "female"]
    height: Annotated[float, Field(gt=0, lt=2.5, description="Height in meters")]
    weight: Annotated[float, Field(gt=0, lt=300, description="Weight in kg")]
    lpa: Annotated[float, Field(gt=0, lt=1000, description="Income in LPA")]
    smoker: bool
    city: str
    occupation: Literal[
        "retired",
        "freelancer",
        "student",
        "government_job",
        "unemployed",
        "private_job",
        "business_owner",
    ]

    @computed_field
    @property
    def bmi(self) -> float:
        return round(self.weight / (self.height ** 2), 2)

    @computed_field
    @property
    def lifestyle_risk(self) -> str:
        if self.smoker and self.bmi > 30:
            return "high"
        elif self.smoker or self.bmi > 27:
            return "medium"
        return "low"

    @computed_field
    @property
    def age_group(self) -> str:
        if self.age < 25:
            return "young"
        elif self.age < 60:
            return "middle_aged"
        return "senior"

    @computed_field
    @property
    def city_tier(self) -> str:
        city = self.city.strip().title()
        if city in tier_1_cities:
            return "tier_1"
        elif city in tier_2_cities:
            return "tier_2"
        return "tier_3"
    

def find_unknown_categories(row: dict) -> list:
    """Return a list of readable problems for values the model never saw."""
    problems = []
    for col, cats in LEARNED.items():
        if col in row and row[col] not in cats:
            problems.append(
                f"'{col}' value {row[col]!r} not in model categories {cats}"
            )
    return problems


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/")
def home():
    return {"message": "Welcome to the Insurance Premium Prediction API!"}


@app.post("/predict")
def predict_premium(data: UserInput):

    row = {
        "bmi": data.bmi,
        "age_group": data.age_group,
        "gender": data.gender,
        "lifestyle_risk": data.lifestyle_risk,
        "city_tier": TIER_MAP[data.city_tier],   # translated to the model's label
        "occupation": data.occupation,
        "income_lpa": data.lpa,
    }

    problems = find_unknown_categories(row)
    if problems:
        return JSONResponse(status_code=400, content={"error": problems})

    input_df = pd.DataFrame([row])

    try:
        prediction = model.predict(input_df)[0]

        response = {"predicted_category": str(prediction)}

        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(input_df)[0]
            response["confidence"] = round(float(max(probs)), 4)
            response["class_probabilities"] = {
                str(c): round(float(p), 4)
                for c, p in zip(model.classes_, probs)
            }

        return JSONResponse(status_code=200, content={"response": response})
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})