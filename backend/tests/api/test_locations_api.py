def test_location_autocomplete_returns_suggestions(client):
    response = client.get("/api/v1/locations/autocomplete", params={"q": "Beng"})
    assert response.status_code == 200
    body = response.json()
    assert body["data_source"] == "mock"
    assert any(s["main_text"] == "Bengaluru" for s in body["suggestions"])


def test_location_autocomplete_short_query_rejected(client):
    response = client.get("/api/v1/locations/autocomplete", params={"q": "B"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_location_details_valid(client):
    response = client.get("/api/v1/locations/details/mock_loc_mysuru")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Mysuru"
    assert body["latitude"] == 12.2958
    assert body["longitude"] == 76.6394


def test_location_details_not_found(client):
    response = client.get("/api/v1/locations/details/does_not_exist")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "LOCATION_NOT_FOUND"
