import pytest

def test_organization_overview(client, auth_headers, test_org):
    response = client.get(
        f"/analytics/overview?org_id={test_org.id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "total_projects" in data
    assert "overall_completion_rate" in data

def test_employee_performance_score(client, auth_headers, test_org):
    response = client.get(
        f"/analytics/employees?org_id={test_org.id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert "performance_score" in data[0]

def test_project_analytics(client, auth_headers, test_org, test_project):
    response = client.get(
        f"/analytics/projects/{test_project.id}?org_id={test_org.id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == test_project.name
    assert "task_completion_rate" in data
    assert isinstance(data["status_counts"], list)

def test_employee_performance_score_unauthorized(client, admin_headers, test_org):
    # Non-admin user tries to access analytics
    response = client.get(
        f"/analytics/employees?org_id={test_org.id}",
        headers=admin_headers
    )
    assert response.status_code == 403
    assert "requires Admin or Manager" in response.json()["detail"]
