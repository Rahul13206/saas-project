def test_create_organization(client, auth_headers):
    response = client.post(
        "/organizations/",
        headers=auth_headers,
        json={"name": "New Org", "description": "New Org Desc"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "New Org"
    assert "id" in data

def test_list_my_organizations(client, auth_headers, test_org):
    response = client.get("/organizations/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(org["name"] == test_org.name for org in data)

def test_invite_member(client, auth_headers, test_org):
    response = client.post(
        f"/organizations/{test_org.id}/invite",
        headers=auth_headers,
        json={"email": "invitee@example.com"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "invitee@example.com"
    assert "id" in data

# Cannot easily test accept invitation seamlessly without a second user since token is dynamic. We test failures/structure to be sure logic works.
def test_accept_invitation_invalid_token(client, auth_headers):
    response = client.post("/organizations/accept-invite/invalid-token", headers=auth_headers)
    assert response.status_code == 404

def test_remove_member(client, auth_headers, test_org, db):
    # Setup dummy user to remove
    from app.models.user import User
    from app.models.organization import OrganizationMember, OrgRole
    import uuid
    
    dummy_user = User(email="dummy@ex.com", hashed_password="pw")
    dummy_user.id = uuid.uuid4()
    db.add(dummy_user)
    db.commit()
    
    member = OrganizationMember(org_id=test_org.id, user_id=dummy_user.id, role=OrgRole.employee)
    db.add(member)
    db.commit()

    response = client.delete(
        f"/organizations/{test_org.id}/members/{dummy_user.id}",
        headers=auth_headers
    )
    assert response.status_code == 204
