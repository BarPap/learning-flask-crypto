def test_register_page_loads(client):
    resp = client.get("/register")
    assert resp.status_code == 200
