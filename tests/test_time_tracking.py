from app.models.time_tracking import TimeLog
import pytest

def test_start_timer(client, auth_headers, test_task):
    response = client.post(
        "/time/start",
        headers=auth_headers,
        json={"task_id": str(test_task.id)}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["task_id"] == str(test_task.id)

def test_start_timer_simultaneous(client, auth_headers, test_task):
    # Already running from previous test if we don't clean DB, but since its a new test session let's start one
    client.post("/time/start", headers=auth_headers, json={"task_id": str(test_task.id)})
    
    response = client.post(
        "/time/start",
        headers=auth_headers,
        json={"task_id": str(test_task.id)}
    )
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]

def test_stop_timer(client, auth_headers, test_task, db):
    # Ensure active timer is clean
    from app.models.time_tracking import TimeLog
    db.query(TimeLog).delete()
    db.commit()
    
    # Start
    client.post("/time/start", headers=auth_headers, json={"task_id": str(test_task.id)})
    
    # Stop
    response = client.post("/time/stop", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["end_time"] is not None
    assert data["duration_minutes"] is not None

def test_weekly_report(client, auth_headers):
    response = client.get("/time/report/weekly", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "total_hours" in data
    assert "daily_breakdown" in data
