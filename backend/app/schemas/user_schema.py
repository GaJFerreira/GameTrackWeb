from pydantic import BaseModel, EmailStr
from typing import Optional
from pydantic import ConfigDict


class UserBase(BaseModel):
    email: EmailStr
    steam_id: str 
    
    personaname: Optional[str] = None
    realname: Optional[str] = None
    avatar: Optional[str] = None
    profileurl: Optional[str] = None
    loccountrycode: Optional[str] = None


class UserCreate(UserBase):
    """User profile data stored in Firestore; credentials live in Firebase Auth."""
    pass


class UserUpdate(BaseModel):
    steam_id: Optional[str] = None


class User(UserBase):
    id: str
    
    model_config = ConfigDict(from_attributes=True)


class UserRegisterResponse(BaseModel):
    user: User
    user_id_gerado: str
    game_count: int
    sync_status: str
