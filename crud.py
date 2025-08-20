from sqlalchemy.orm import Session
from sqlalchemy import and_
from models import User, Group, Expense, ExpenseSplit, Balance
from schemas import UserCreate, GroupCreate, ExpenseEqualCreate, ExpenseExactCreate
from typing import List, Optional


def create_user(db: Session, user: UserCreate) -> User:
    db_user = User(name=user.name, email=user.email)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)     
    return db_user

def get_user(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()

def get_user_by_name(db: Session, name: str) -> Optional[User]:
    return db.query(User).filter(User.name == name).first()

def get_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
    return db.query(User).offset(skip).limit(limit).all()

def create_group(db: Session, group: GroupCreate) -> Group:
    db_group = Group(name=group.name, description=group.description)
    db.add(db_group)
    db.commit()
    db.refresh(db_group)
    return db_group

def get_group(db: Session, group_id: int) -> Optional[Group]:
    return db.query(Group).filter(Group.id == group_id).first()

def get_group_by_name(db: Session, name: str) -> Optional[Group]:
    return db.query(Group).filter(Group.name == name).first()

def get_groups(db: Session, skip: int = 0, limit: int = 100) -> List[Group]:
    return db.query(Group).offset(skip).limit(limit).all()

def add_member_to_group(db: Session, group_id: int, user_id: int) -> bool:
    group = get_group(db, group_id)
    user = get_user(db, user_id)
    
    if not group or not user:
        return False
    
    if user in group.members:
        return False
    
    group.members.append(user)
    
   
    balance = Balance(group_id=group_id, user_id=user_id, balance=0.0)
    db.add(balance)
    
    db.commit()
    return True

def remove_member_from_group(db: Session, group_id: int, user_id: int) -> bool:
    group = get_group(db, group_id)
    user = get_user(db, user_id)
    
    if not group or not user or user not in group.members:
        return False
    
    group.members.remove(user)
    
    
    balance = db.query(Balance).filter(
        and_(Balance.group_id == group_id, Balance.user_id == user_id)
    ).first()
    if balance:
        db.delete(balance)
    
    db.commit()
    return True


def create_equal_expense(db: Session, expense: ExpenseEqualCreate) -> Optional[Expense]:
    
    group = get_group(db, expense.group_id)
    payer = get_user(db, expense.paid_by_id)
    
    if not group or not payer:
        return None
    
    
    users_to_split = []
    for user_id in expense.split_between:
        user = get_user(db, user_id)
        if not user or user not in group.members:
            return None
        users_to_split.append(user)
    
    
    db_expense = Expense(
        amount=expense.amount,
        description=expense.description,
        split_type="equal",
        group_id=expense.group_id,
        paid_by_id=expense.paid_by_id
    )
    db.add(db_expense)
    db.flush()  
    
    
    split_amount = expense.amount / len(expense.split_between)
    
    
    for user_id in expense.split_between:
        split = ExpenseSplit(
            expense_id=db_expense.id,
            user_id=user_id,
            amount=split_amount
        )
        db.add(split)
    
   
    update_balances_for_expense(db, db_expense.id, expense.paid_by_id, expense.split_between, split_amount)
    
    db.commit()
    db.refresh(db_expense)
    return db_expense

def create_exact_expense(db: Session, expense: ExpenseExactCreate) -> Optional[Expense]:
    
    group = get_group(db, expense.group_id)
    payer = get_user(db, expense.paid_by_id)
    
    if not group or not payer:
        return None
    
    
    total_split = sum(split.amount for split in expense.splits)
    if abs(total_split - expense.amount) > 0.01:
        return None
    
    
    for split in expense.splits:
        user = get_user(db, split.user_id)
        if not user or user not in group.members:
            return None
    
    
    db_expense = Expense(
        amount=expense.amount,
        description=expense.description,
        split_type="exact",
        group_id=expense.group_id,
        paid_by_id=expense.paid_by_id
    )
    db.add(db_expense)
    db.flush() 
    
   
    for split in expense.splits:
        db_split = ExpenseSplit(
            expense_id=db_expense.id,
            user_id=split.user_id,
            amount=split.amount
        )
        db.add(db_split)
    
   
    update_balances_for_exact_expense(db, db_expense.id, expense.paid_by_id, expense.splits)
    
    db.commit()
    db.refresh(db_expense)
    return db_expense

def update_balances_for_expense(db: Session, expense_id: int, paid_by_id: int, split_between: List[int], split_amount: float):
    expense = db.query(Expense).filter(Expense.id == expense_id).first()
    if not expense:
        return
    
    for user_id in split_between:
        balance = db.query(Balance).filter(
            and_(Balance.group_id == expense.group_id, Balance.user_id == user_id)
        ).first()
        
        if balance:
            if user_id == paid_by_id:
                balance.balance += expense.amount - split_amount
            else:
                balance.balance -= split_amount

def update_balances_for_exact_expense(db: Session, expense_id: int, paid_by_id: int, splits):
    expense = db.query(Expense).filter(Expense.id == expense_id).first()
    if not expense:
        return
    
    for split in splits:
        balance = db.query(Balance).filter(
            and_(Balance.group_id == expense.group_id, Balance.user_id == split.user_id)
        ).first()
        
        if balance:
            if split.user_id == paid_by_id:
                balance.balance += expense.amount - split.amount
            else:
                balance.balance -= split.amount

def get_expenses(db: Session, group_id: int, skip: int = 0, limit: int = 100) -> List[Expense]:
    return db.query(Expense).filter(Expense.group_id == group_id).offset(skip).limit(limit).all()

def get_expense(db: Session, expense_id: int) -> Optional[Expense]:
    return db.query(Expense).filter(Expense.id == expense_id).first()


def get_group_balances(db: Session, group_id: int) -> List[Balance]:
    return db.query(Balance).filter(Balance.group_id == group_id).all()

def get_user_balance_in_group(db: Session, group_id: int, user_id: int) -> Optional[Balance]:
    return db.query(Balance).filter(
        and_(Balance.group_id == group_id, Balance.user_id == user_id)
    ).first()