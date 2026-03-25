from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from app.api import deps
from app.core.database import get_db
from app.models.user import User
from app.models.organization import OrgRole
from app.schemas.organization import (
    OrganizationCreate, OrganizationUpdate, Organization, 
    OrganizationMemberResponse, InviteCreate, InvitationResponse, OrgMemberRoleUpdate
)
from app.services import organization_service

router = APIRouter()

@router.post("/", response_model=Organization, status_code=status.HTTP_201_CREATED)
def create_organization(
    org_in: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return organization_service.create_organization(db=db, org_in=org_in, user_id=current_user.id)

@router.get("/", response_model=List[Organization], status_code=status.HTTP_200_OK)
def list_organizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return organization_service.get_user_organizations(db=db, user_id=current_user.id)

@router.get("/{id}", response_model=Organization, status_code=status.HTTP_200_OK)
def get_organization(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return organization_service.get_organization(db=db, org_id=id, user_id=current_user.id)

@router.put("/{id}", response_model=Organization, status_code=status.HTTP_200_OK)
def update_organization(
    id: UUID,
    org_in: OrganizationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return organization_service.update_organization(db=db, org_id=id, user_id=current_user.id, org_in=org_in)

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_organization(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    organization_service.delete_organization(db=db, org_id=id, user_id=current_user.id)
    return None

@router.post("/{id}/invite", response_model=InvitationResponse, status_code=status.HTTP_200_OK)
def invite_member(
    id: UUID,
    invite_in: InviteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return organization_service.invite_member(db=db, org_id=id, admin_id=current_user.id, email=invite_in.email)

@router.post("/accept-invite/{token}", response_model=Organization, status_code=status.HTTP_200_OK)
def accept_invitation(
    token: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return organization_service.accept_invitation(db=db, token=token, user_id=current_user.id)

@router.get("/{id}/members", response_model=List[OrganizationMemberResponse], status_code=status.HTTP_200_OK)
def list_members(
    id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    return organization_service.get_organization_members(db=db, org_id=id, user_id=current_user.id)

@router.patch("/{id}/members/{user_id}/role", response_model=dict, status_code=status.HTTP_200_OK)
def mutate_member_role(
    id: UUID,
    user_id: UUID,
    role_in: OrgMemberRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    organization_service.update_member_role(db=db, org_id=id, admin_id=current_user.id, target_user_id=user_id, new_role=role_in.role)
    return {"msg": "Role updated successfully"}

@router.delete("/{id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def kick_member(
    id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    organization_service.remove_member(db=db, org_id=id, admin_id=current_user.id, target_user_id=user_id)
    return None
