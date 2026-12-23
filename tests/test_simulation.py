import pytest

from app import create_app
from backend.ai.case_generator import CONTEXTS, LEVELS, generate
from backend.distributions import REGISTRY
from backend.simulation.common import simulate


def default(d):
    params = {s["key"]: s["default"] for s in d.params}
    mean = d.moments(params)[0]
    x = int(round(mean)) if d.category == "discrete" else mean
    return params, {"type": "le", "x": x}


@pytest.mark.parametrize("name", REGISTRY)
def test_converges_and_reproducible(name):
    params, query = default(REGISTRY[name])
    a = simulate(name, params, query, 100_000, seed=1)
    assert a["difference"] < 0.01
    assert a["mean"] == pytest.approx(a["theory_mean"], rel=0.02)
    assert simulate(name, params, query, 50, seed=7)["samples"] == simulate(name, params, query, 50, seed=7)["samples"]


@pytest.mark.parametrize("name", REGISTRY)
def test_case_generator_always_valid(name):
    for level in LEVELS:
        for i in range(30):
            out = generate(name, level, 1, CONTEXTS[i % len(CONTEXTS)], seed=i)
            assert 0 <= out["cases"][0]["calculation"]["probability"] <= 1


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("config.Config.AI_API_KEY", "")
    return create_app(f"sqlite:///{tmp_path}/t.db").test_client()


@pytest.mark.parametrize("name", REGISTRY)
def test_api_flow(client, name):
    params, query = default(REGISTRY[name])
    payload = {"parameters": params, "query": query}
    r = client.post(f"/api/calculate/{name}", json={**payload, "save": True})
    assert r.status_code == 200
    cid = r.json["id"]
    assert client.post(f"/api/simulation/{name}", json={**payload, "count": 200, "seed": 3}).status_code == 200
    assert client.get(f"/api/history/{cid}").json["simulation"]["count"] == 200
    assert client.get(f"/api/history/{cid}/pdf").data.startswith(b"%PDF")
    assert client.delete(f"/api/history/{cid}").status_code == 200
    assert client.get(f"/api/history/{cid}").status_code == 404
    assert client.get(f"/learn/{name}").status_code == 200


def test_pages_and_errors(client):
    for url in ["/", "/discrete", "/continuous", "/calculator", "/visualization", "/simulation", "/ai",
                "/case-study", "/history", "/about"]:
        assert client.get(url).status_code == 200, url
    assert client.post("/api/calculate/binomial", data="x").status_code == 400
    assert client.post("/api/calculate/nope", json={}).status_code == 400
    assert client.post("/api/ai/explanation", json={"question": "Apa itu PMF?"}).status_code == 503
    case = client.post("/api/ai/case-study", json={"distribution": "poisson", "count": 2}).json
    assert client.get(f"/api/case-study/{case['id']}/pdf").data.startswith(b"%PDF")
