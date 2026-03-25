from pydantic import BaseModel, EmailStr
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from app.models.organization import OrgRole, InviteStatus
from app.schemas.user import User

class OrganizationBase(BaseModel):
    name: str
    description: Optional[str] = None

class OrganizationCreate(OrganizationBase):
    pass

class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class OrganizationInDBBase(OrganizationBase):
    id: UUID
    owner_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class Organization(OrganizationInDBBase):
    pass

class OrgMemberRoleUpdate(BaseModel):
    role: OrgRole

class OrganizationMemberBase(BaseModel):
    org_id: UUID
    user_id: UUID
    role: OrgRole
    joined_at: datetime
    is_active: bool

    class Config:
        from_attributes = True

class OrganizationMemberResponse(OrganizationMemberBase):
    id: UUID
    user: User

class InviteCreate(BaseModel):
    email: EmailStr

class InvitationResponse(BaseModel):
    id: UUID
    org_id: UUID
    email: EmailStr
    status: InviteStatus
    expires_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True

class OrganizationStats(BaseModel):
    total_members: int
    total_projects: int
    total_tasks: int
    created_date: datetime
