def test_create_project(client, auth_headers, test_org):
    response = client.post(
        f"/projects/?org_id={test_org.id}",
        headers=auth_headers,
        json={"name": "New Project"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "New Project"

def test_list_projects(client, auth_headers, test_org, test_project):
    response = client.get(
        f"/projects/?org_id={test_org.id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["name"] == test_project.name

def test_create_task(client, auth_headers, test_project):
    response = client.post(
        f"/tasks/?project_id={test_project.id}",
        headers=auth_headers,
        json={"title": "New Task", "priority": "high"}
    )
    assert response.status_code == 201
    assert response.json()["title"] == "New Task"

def test_update_task_status(client, auth_headers, test_task):
    response = client.patch(
        f"/tasks/{test_task.id}/status",
        headers=auth_headers,
        json={"status": "done"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "done"

def test_file_upload_on_task(client, auth_headers, test_task):
    # Simulate a small text file upload
    file_content = b"Simulated file content"
    files = {"file": ("test.txt", file_content, "text/plain")}
    response = client.post(
        f"/tasks/{test_task.id}/upload",
        headers=auth_headers,
        files=files
    )
    assert response.status_code == 200
    data = response.json()
    assert "uploads/" in data["file_url"]
    assert "test.txt" in data["file_url"]
