from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = None

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class GroupBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None

class GroupCreate(GroupBase):
    pass

class GroupResponse(GroupBase):
    id: int
    created_at: datetime
    members: List[UserResponse] = []
    
    class Config:
        from_attributes = True


class ExpenseSplitCreate(BaseModel):
    user_id: int
    amount: float = Field(..., gt=0)

class ExpenseBase(BaseModel):
    amount: float = Field(..., gt=0)
    description: Optional[str] = None
    split_type: str = Field(..., pattern="^(equal|exact)Rs")

class ExpenseEqualCreate(ExpenseBase):
    group_id: int
    paid_by_id: int
    split_between: List[int] 

class ExpenseExactCreate(ExpenseBase):
    group_id: int
    paid_by_id: int
    splits: List[ExpenseSplitCreate]

class ExpenseSplitResponse(BaseModel):
    id: int
    user_id: int
    amount: float
    user: UserResponse
    
    class Config:
        from_attributes = True

class ExpenseResponse(ExpenseBase):
    id: int
    group_id: int
    paid_by_id: int
    created_at: datetime
    payer: UserResponse
    splits: List[ExpenseSplitResponse] = []
    
    class Config:
        from_attributes = True


class BalanceResponse(BaseModel):
    id: int
    group_id: int
    user_id: int
    balance: float
    updated_at: datetime
    user: UserResponse
    
    class Config:
        from_attributes = True


class AddMemberRequest(BaseModel):
    user_id: int

class MessageResponse(BaseModel):
    message: str
    success: bool = True

class ErrorResponse(BaseModel):
    detail: str
    success: bool = False