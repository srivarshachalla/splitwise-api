from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import sys
import os


sys.path.append(os.path.dirname(os.path.abspath(__file__)))


import crud
import models
import schemas
from database import get_db, engine


models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Splitwise API",
    description="A REST API for managing shared expenses",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "Welcome to Splitwise API"}


@app.post("/users/", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Create a new user"""
    
    existing_user = crud.get_user_by_name(db, user.name)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this name already exists"
        )
    return crud.create_user(db=db, user=user)

@app.get("/users/", response_model=List[schemas.UserResponse])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all users"""
    users = crud.get_users(db, skip=skip, limit=limit)
    return users

@app.get("/users/{user_id}", response_model=schemas.UserResponse)
def read_user(user_id: int, db: Session = Depends(get_db)):
    """Get user by ID"""
    user = crud.get_user(db, user_id=user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user


@app.post("/groups/", response_model=schemas.GroupResponse, status_code=status.HTTP_201_CREATED)
def create_group(group: schemas.GroupCreate, db: Session = Depends(get_db)):
    """Create a new group"""
    
    existing_group = crud.get_group_by_name(db, group.name)
    if existing_group:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group with this name already exists"
        )
    return crud.create_group(db=db, group=group)

@app.get("/groups/", response_model=List[schemas.GroupResponse])
def read_groups(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all groups"""
    groups = crud.get_groups(db, skip=skip, limit=limit)
    return groups

@app.get("/groups/{group_id}", response_model=schemas.GroupResponse)
def read_group(group_id: int, db: Session = Depends(get_db)):
    """Get group by ID"""
    group = crud.get_group(db, group_id=group_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found"
        )
    return group

@app.post("/groups/{group_id}/members", response_model=schemas.MessageResponse)
def add_member_to_group(
    group_id: int, 
    member_request: schemas.AddMemberRequest, 
    db: Session = Depends(get_db)
):
    """Add a member to a group"""
    success = crud.add_member_to_group(db, group_id=group_id, user_id=member_request.user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to add member to group. Check if group and user exist, and user is not already a member."
        )
    return schemas.MessageResponse(message="Member added to group successfully")

@app.delete("/groups/{group_id}/members/{user_id}", response_model=schemas.MessageResponse)
def remove_member_from_group(group_id: int, user_id: int, db: Session = Depends(get_db)):
    """Remove a member from a group"""
    success = crud.remove_member_from_group(db, group_id=group_id, user_id=user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to remove member from group. Check if group and user exist, and user is a member."
        )
    return schemas.MessageResponse(message="Member removed from group successfully")


@app.post("/expenses/equal", response_model=schemas.ExpenseResponse, status_code=status.HTTP_201_CREATED)
def create_equal_expense(expense: schemas.ExpenseEqualCreate, db: Session = Depends(get_db)):
    """Create an expense with equal split"""
    db_expense = crud.create_equal_expense(db=db, expense=expense)
    if db_expense is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create expense. Check if group exists, payer is valid, and all users are group members."
        )
    return db_expense

@app.post("/expenses/exact", response_model=schemas.ExpenseResponse, status_code=status.HTTP_201_CREATED)
def create_exact_expense(expense: schemas.ExpenseExactCreate, db: Session = Depends(get_db)):
    """Create an expense with exact split"""
    db_expense = crud.create_exact_expense(db=db, expense=expense)
    if db_expense is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create expense. Check if group exists, payer is valid, split amounts add up, and all users are group members."
        )
    return db_expense

@app.get("/groups/{group_id}/expenses", response_model=List[schemas.ExpenseResponse])
def read_group_expenses(group_id: int, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all expenses for a group"""
    group = crud.get_group(db, group_id=group_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found"
        )
    expenses = crud.get_expenses(db, group_id=group_id, skip=skip, limit=limit)
    return expenses

@app.get("/expenses/{expense_id}", response_model=schemas.ExpenseResponse)
def read_expense(expense_id: int, db: Session = Depends(get_db)):
    """Get expense by ID"""
    expense = crud.get_expense(db, expense_id=expense_id)
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found"
        )
    return expense


@app.get("/groups/{group_id}/balances", response_model=List[schemas.BalanceResponse])
def read_group_balances(group_id: int, db: Session = Depends(get_db)):
    """Get all balances for a group"""
    group = crud.get_group(db, group_id=group_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found"
        )
    balances = crud.get_group_balances(db, group_id=group_id)
    return balances

@app.get("/groups/{group_id}/balances/{user_id}", response_model=schemas.BalanceResponse)
def read_user_balance_in_group(group_id: int, user_id: int, db: Session = Depends(get_db)):
    """Get user's balance in a specific group"""
    balance = crud.get_user_balance_in_group(db, group_id=group_id, user_id=user_id)
    if balance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Balance not found for user in this group"
        )
    return balance


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "Splitwise API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)