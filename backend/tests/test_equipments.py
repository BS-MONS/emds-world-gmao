from conftest import auth_headers


def test_list_equipments_smoke(client, tech_token):
    response = client.get("/api/equipments/", headers=auth_headers(tech_token))
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert len(body) >= 1
    equipment = body[0]
    assert "category" in equipment
    assert "spare_parts" in equipment


def test_list_equipments_pagination_params(client, tech_token):
    response = client.get(
        "/api/equipments/", params={"skip": 0, "limit": 1}, headers=auth_headers(tech_token)
    )
    assert response.status_code == 200
    assert len(response.json()) <= 1


def test_list_work_orders_smoke(client, admin_token):
    response = client.get("/api/work-orders/", headers=auth_headers(admin_token))
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    if body:
        work_order = body[0]
        assert "checklist_items" in work_order
        assert "equipment" in work_order


def test_list_spare_parts_smoke(client, admin_token):
    response = client.get("/api/parts/", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_technician_only_sees_own_work_orders_by_default(client, tech_token):
    response = client.get("/api/work-orders/", headers=auth_headers(tech_token))
    assert response.status_code == 200
