from datetime import datetime, timedelta
import secrets
from uuid import UUID
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.organization import Organization, OrganizationMember, OrgRole, Invitation, InviteStatus
from app.schemas.organization import OrganizationCreate, OrganizationUpdate
from app.models.user import User

def get_org_member(db: Session, org_id: str, user_id: str) -> Optional[OrganizationMember]:
    return db.query(OrganizationMember).filter(
        OrganizationMember.org_id == org_id,
        OrganizationMember.user_id == user_id,
        OrganizationMember.is_active == True
    ).first()

def check_org_admin(db: Session, org_id: str, user_id: str) -> OrganizationMember:
    member = get_org_member(db, org_id, user_id)
    if not member or member.role != OrgRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions. Organization Admin role required."
        )
    return member

def create_organization(db: Session, org_in: OrganizationCreate, user_id: str) -> Organization:
    # Create Organization
    db_org = Organization(
        name=org_in.name,
        description=org_in.description,
        owner_id=user_id
    )
    db.add(db_org)
    db.commit()
    db.refresh(db_org)
    
    # Automatically add creator as Admin
    db_member = OrganizationMember(
        org_id=db_org.id,
        user_id=user_id,
        role=OrgRole.admin
    )
    db.add(db_member)
    db.commit()
    
    return db_org

def get_user_organizations(db: Session, user_id: str) -> List[Organization]:
    memberships = db.query(OrganizationMember).filter(
        OrganizationMember.user_id == user_id,
        OrganizationMember.is_active == True
    ).all()
    return [m.organization for m in memberships]

def get_organization(db: Session, org_id: str, user_id: str) -> Organization:
    member = get_org_member(db, org_id, user_id)
    if not member:
        raise HTTPException(status_code=404, detail="Organization not found or you are not a member.")
    return member.organization

def update_organization(db: Session, org_id: str, user_id: str, org_in: OrganizationUpdate) -> Organization:
    check_org_admin(db, org_id, user_id)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    
    if org_in.name is not None:
        org.name = org_in.name
    if org_in.description is not None:
        org.description = org_in.description
        
    db.commit()
    db.refresh(org)
    return org

def delete_organization(db: Session, org_id: str, user_id: str):
    check_org_admin(db, org_id, user_id)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    db.delete(org)
    db.commit()

def invite_member(db: Session, org_id: str, admin_id: str, email: str) -> Invitation:
    check_org_admin(db, org_id, admin_id)
    
    # Check if already a member
    user = db.query(User).filter(User.email == email).first()
    if user:
        existing_member = get_org_member(db, org_id, user.id)
        if existing_member:
            raise HTTPException(status_code=400, detail="User is already a member of this organization")
            
    # Check if pending invitation exists
    pending_invite = db.query(Invitation).filter(
        Invitation.org_id == org_id,
        Invitation.email == email,
        Invitation.status == InviteStatus.pending
    ).first()
    if pending_invite:
        if pending_invite.expires_at > datetime.utcnow():
            raise HTTPException(status_code=400, detail="A pending invitation has already been sent to this email")
        else:
            pending_invite.status = InviteStatus.expired
            db.commit()
            
    # Generate token
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=48)
    
    invitation = Invitation(
        org_id=org_id,
        email=email,
        invite_token=token,
        expires_at=expires_at
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return invitation

def accept_invitation(db: Session, token: str, user_id: str) -> Organization:
    invitation = db.query(Invitation).filter(
        Invitation.invite_token == token,
        Invitation.status == InviteStatus.pending
    ).first()
    
    if not invitation:
        raise HTTPException(status_code=404, detail="Invalid or expired invitation")
    if invitation.expires_at < datetime.utcnow():
        invitation.status = InviteStatus.expired
        db.commit()
        raise HTTPException(status_code=400, detail="Invitation has expired")
        
    user = db.query(User).filter(User.id == user_id).first()
    if user.email != invitation.email:
        raise HTTPException(status_code=400, detail="Invitation email does not match user email")
        
    # Check if already member
    existing_member = get_org_member(db, invitation.org_id, user_id)
    if existing_member:
        invitation.status = InviteStatus.accepted
        db.commit()
        return existing_member.organization
        
    # Add member
    member = OrganizationMember(
        org_id=invitation.org_id,
        user_id=user_id,
        role=OrgRole.employee
    )
    invitation.status = InviteStatus.accepted
    db.add(member)
    db.commit()
    
    return member.organization

def get_organization_members(db: Session, org_id: str, user_id: str) -> List[OrganizationMember]:
    # Ensure current user is a member
    member = get_org_member(db, org_id, user_id)
    if not member:
        raise HTTPException(status_code=404, detail="Organization not found")
        
    return db.query(OrganizationMember).filter(
        OrganizationMember.org_id == org_id,
        OrganizationMember.is_active == True
    ).all()

def update_member_role(db: Session, org_id: str, admin_id: str, target_user_id: str, new_role: OrgRole) -> OrganizationMember:
    check_org_admin(db, org_id, admin_id)
    
    # Prevent changing your own role
    if str(admin_id) == str(target_user_id):
        raise HTTPException(status_code=400, detail="Cannot change your own role")
        
    target_member = get_org_member(db, org_id, target_user_id)
    if not target_member:
        raise HTTPException(status_code=404, detail="Member not found in organization")
        
    # Prevent owner from changing their own role nicely
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if org.owner_id == target_member.user_id and new_role != OrgRole.admin:
        raise HTTPException(status_code=400, detail="Cannot demote the organization owner")
        
    target_member.role = new_role
    db.commit()
    db.refresh(target_member)
    return target_member

def remove_member(db: Session, org_id: str, admin_id: str, target_user_id: str):
    check_org_admin(db, org_id, admin_id)
    
    target_member = get_org_member(db, org_id, target_user_id)
    if not target_member:
        raise HTTPException(status_code=404, detail="Member not found in organization")
        
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if org.owner_id == target_member.user_id:
        raise HTTPException(status_code=400, detail="Cannot remove the organization owner")
        
    # Prevent removing the last admin
    if target_member.role == OrgRole.admin:
        admin_count = db.query(OrganizationMember).filter(
            OrganizationMember.org_id == org_id,
            OrganizationMember.role == OrgRole.admin,
            OrganizationMember.is_active == True
        ).count()
        if admin_count <= 1:
            raise HTTPException(status_code=400, detail="Cannot remove the only admin of the organization")
            
    db.delete(target_member)
    db.commit()

def cancel_invitation(db: Session, org_id: str, admin_id: str, invitation_id: str):
    check_org_admin(db, org_id, admin_id)
    invitation = db.query(Invitation).filter(
        Invitation.id == invitation_id,
        Invitation.org_id == org_id
    ).first()
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found")
        
    if invitation.status != InviteStatus.pending:
        raise HTTPException(status_code=400, detail="Only pending invitations can be cancelled")
        
    db.delete(invitation)
    db.commit()

def get_organization_stats(db: Session, org_id: str, user_id: str) -> dict:
    org = get_organization(db, org_id, user_id)
    
    total_members = db.query(OrganizationMember).filter(
        OrganizationMember.org_id == org_id,
        OrganizationMember.is_active == True
    ).count()
    
    from app.models.project import Project, Task
    
    total_projects = db.query(Project).filter(Project.org_id == org_id).count()
    
    total_tasks = db.query(Task).join(Project).filter(Project.org_id == org_id).count()
    
    return {
        "total_members": total_members,
        "total_projects": total_projects,
        "total_tasks": total_tasks,
        "created_date": org.created_at
    }
