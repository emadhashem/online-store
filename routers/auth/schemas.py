
from pydantic import ConfigDict, EmailStr, BaseModel, Field
from typing import Annotated
from database.models import Role


class RegisterUser(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(min_length=8, max_length=72)]
    role: Role = Role.USER  # Default role is "user"



class LoginUser(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    email: EmailStr
    role: Role

    model_config = ConfigDict(
        from_attributes=True
    )


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserOut

class RefreshTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: Annotated[str, Field(min_length=4, max_length=128)]  # i will keep it 4 for testing purposes  
