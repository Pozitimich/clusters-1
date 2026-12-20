def _admin_headers():
    return {"X-Admin-Token": "test-admin"}


def test_register_login_view_draft(client, basic_config):
    r = client.post(
        "/admin/sessions",
        json={
            "session_id": basic_config.session_id,
            "map_width": basic_config.map_width,
            "map_height": basic_config.map_height,
            "target_location_count": basic_config.target_location_count,
            "location_ratios": basic_config.location_ratios,
            "min_distance": basic_config.min_distance,
            "seed": basic_config.seed,
            "session_turns": basic_config.session_turns,
        },
        headers=_admin_headers(),
    )
    assert r.status_code == 200

    r = client.post(
        "/register",
        json={"session_id": basic_config.session_id, "login": "alice", "password": "pw"},
    )
    assert r.status_code == 200

    r = client.post(
        "/auth/login",
        json={"session_id": basic_config.session_id, "login": "alice", "password": "pw"},
    )
    assert r.status_code == 200

    r = client.get(f"/game/{basic_config.session_id}/view")
    assert r.status_code == 200
    data = r.json()
    assert data["player"]["login"] == "alice"
    assert "rules" in data

    r = client.post(
        f"/game/{basic_config.session_id}/draft",
        json={"actions": []},
    )
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_requires_auth(client, basic_config):
    r = client.get(f"/game/{basic_config.session_id}/view")
    assert r.status_code == 401
def test_move_unit_with_null_route(client, basic_config):
    r = client.post(
        "/admin/sessions",
        json={
            "session_id": basic_config.session_id,
            "map_width": basic_config.map_width,
            "map_height": basic_config.map_height,
            "target_location_count": basic_config.target_location_count,
            "location_ratios": basic_config.location_ratios,
            "min_distance": basic_config.min_distance,
            "seed": basic_config.seed,
            "session_turns": basic_config.session_turns,
        },
        headers=_admin_headers(),
    )
    assert r.status_code == 200
    r = client.post(
        "/register",
        json={"session_id": basic_config.session_id, "login": "alice", "password": "pw"},
    )
    assert r.status_code == 200
    r = client.post(
        "/auth/login",
        json={"session_id": basic_config.session_id, "login": "alice", "password": "pw"},
    )
    assert r.status_code == 200
    r = client.post(
        f"/game/{basic_config.session_id}/draft",
        json={
            "actions": [
                {
                    "kind": "move_unit",
                    "unit_id": "nonexistent",
                    "target_location_id": "nonexistent",
                    "route": None,
                }
            ]
        },
    )
    assert r.status_code == 200
    assert r.json()["ok"] is True
def test_view_history_turn(client, basic_config):
    r = client.post(
        "/admin/sessions",
        json={
            "session_id": basic_config.session_id,
            "map_width": basic_config.map_width,
            "map_height": basic_config.map_height,
            "target_location_count": basic_config.target_location_count,
            "location_ratios": basic_config.location_ratios,
            "min_distance": basic_config.min_distance,
            "seed": basic_config.seed,
            "session_turns": basic_config.session_turns,
        },
        headers=_admin_headers(),
    )
    assert r.status_code == 200
    client.post(
        "/register",
        json={"session_id": basic_config.session_id, "login": "alice", "password": "pw"},
    )
    client.post(
        "/auth/login",
        json={"session_id": basic_config.session_id, "login": "alice", "password": "pw"},
    )
    r = client.post(
        f"/admin/sessions/{basic_config.session_id}/turn",
        headers=_admin_headers(),
    )
    assert r.status_code == 200
    r = client.get(f"/game/{basic_config.session_id}/view?turn=1")
    assert r.status_code == 200
    data = r.json()
    assert data["is_history"] is True
    assert data["viewing_turn"] == 1
    assert data["draft"] == []
