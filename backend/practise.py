from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Employee(BaseModel):
    id:int
    name:str
    salary:float
    
employees = {}


@app.post("/employees")
def create_employee(data:Employee):
    id +=1
    employees[id] = data
    return {"message":"Employee created successfully"}


def get_employee():
    return employees

def get_one_employee():
    return employees[employee[id]]
    
    