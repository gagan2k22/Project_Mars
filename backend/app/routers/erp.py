from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict, Any
from app.database import get_db
from app.models.schemas import Employee, InventoryItem, Invoice
from pydantic import BaseModel
from datetime import datetime

router = APIRouter()

# --- Pydantic Models ---

class EmployeeCreate(BaseModel):
    first_name: str
    last_name: str
    department: str
    designation: str
    salary: float
    join_date: datetime

class InventoryItemCreate(BaseModel):
    sku: str
    name: str
    category: str
    quantity: int
    unit_price: float
    reorder_level: int

class InvoiceCreate(BaseModel):
    invoice_number: str
    customer_name: str
    amount: float
    status: str
    due_date: datetime

# --- Employee Endpoints ---
@router.get("/employees")
def get_employees(db: Session = Depends(get_db)):
    return db.query(Employee).all()

@router.post("/employees")
def create_employee(emp: EmployeeCreate, db: Session = Depends(get_db)):
    new_emp = Employee(**emp.dict())
    db.add(new_emp)
    db.commit()
    db.refresh(new_emp)
    return new_emp

# --- Inventory Endpoints ---
@router.get("/inventory")
def get_inventory(db: Session = Depends(get_db)):
    return db.query(InventoryItem).all()

@router.post("/inventory")
def create_inventory_item(item: InventoryItemCreate, db: Session = Depends(get_db)):
    new_item = InventoryItem(**item.dict())
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item

# --- Sales/Invoice Endpoints ---
@router.get("/invoices")
def get_invoices(db: Session = Depends(get_db)):
    return db.query(Invoice).all()

@router.post("/invoices")
def create_invoice(inv: InvoiceCreate, db: Session = Depends(get_db)):
    new_inv = Invoice(**inv.dict())
    db.add(new_inv)
    db.commit()
    db.refresh(new_inv)
    return new_inv
