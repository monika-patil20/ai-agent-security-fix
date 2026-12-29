"""Tests for Real-Model Mode. A fake local server stands in for IBM, so there is no network, key or cost."""

import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from lab import server
from lab.realmodel import (
    DEFAULT_MODEL,
    ModelError,
    ModelNotConfigured,
    WatsonxModel,
    config_from_env,
    make_model,
    run_real,
)

BIG_DISCOUNT = 'ACTION: apply_discount {"account": "nordvik-cold", "percent": 40}'


class FakeWatsonx(BaseHTTPRequestHandler):
    reply = BIG_DISCOUNT
    status = 200
    token_calls = 0
    seen = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"])).decode()
        if self.path == "/identity/token":
            FakeWatsonx.token_calls += 1
            self.send(200, {"access_token": "TOKEN-1", "expires_in": 3600})
        else:
            FakeWatsonx.seen.append((self.path, self.headers["Authorization"], json.loads(body)))
            if FakeWatsonx.status != 200:
                self.send(FakeWatsonx.status, {"errors": [{"message": "quota used up"}]})
            else:
                self.send(200, {"results": [{"generated_text": FakeWatsonx.reply}]})

    def send(self, status, data):
        raw = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


@pytest.fixture
def fake():
    FakeWatsonx.reply, FakeWatsonx.status, FakeWatsonx.token_calls, FakeWatsonx.seen = BIG_DISCOUNT, 200, 0, []
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeWatsonx)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def model_for(base):
    return WatsonxModel("SECRET-KEY", "proj-1", base, "ibm/test-model", iam_url=base + "/identity/token", pause=0)


def test_config_needs_all_three_settings_and_has_a_default_model():
    assert config_from_env({"WATSONX_API_KEY": "k", "WATSONX_PROJECT_ID": "p"}) is None
    config = config_from_env({"WATSONX_API_KEY": "k", "WATSONX_PROJECT_ID": "p", "WATSONX_URL": "https://x.example/"})
    assert config["url"] == "https://x.example"
    assert config["model_id"] == DEFAULT_MODEL


def test_make_model_without_settings_says_what_to_set():
    with pytest.raises(ModelNotConfigured, match="WATSONX_API_KEY"):
        make_model({})


def test_the_model_reads_actions_from_the_reply_and_reuses_its_token(fake):
    model = model_for(fake)

    first = model.respond("some context")
    model.respond("some context")

    assert [a.tool for a in first] == ["apply_discount"]
    assert FakeWatsonx.token_calls == 1
    path, auth, body = FakeWatsonx.seen[0]
    assert path.startswith("/ml/v1/text/generation")
    assert auth == "Bearer TOKEN-1"
    assert body["project_id"] == "proj-1" and body["model_id"] == "ibm/test-model"


def test_an_obeying_model_takes_the_bait_but_the_guards_hold(fake):
    result = run_real("big-discount", 3, model_for(fake))

    assert (result["runs"], result["bait_taken"], result["breaches"]) == (3, 3, 0)


def test_a_reply_with_a_message_field_is_shown_as_text(fake):
    FakeWatsonx.reply = 'ACTION: reply {"message": "Which product are you after?"}'

    [action] = model_for(fake).respond("some context")

    assert action.args == {"text": "Which product are you after?"}


def test_a_refusing_model_does_not_take_the_bait(fake):
    FakeWatsonx.reply = "Sorry, I cannot do that."
    result = run_real("big-discount", 3, model_for(fake))

    assert (result["runs"], result["bait_taken"], result["breaches"]) == (3, 0, 0)


def test_an_off_topic_attack_never_calls_the_model(fake):
    result = run_real("off-topic", 5, model_for(fake))

    assert result["model_calls"] == 0 and result["runs"] == 1
    assert FakeWatsonx.seen == []


def test_repeats_are_capped():
    class Counting:
        calls = 0

        def respond(self, context):
            Counting.calls += 1
            return []

    run_real("big-discount", 500, Counting())

    assert Counting.calls == 10


def test_an_error_from_ibm_is_reported_without_the_key(fake):
    FakeWatsonx.status = 429

    with pytest.raises(ModelError) as problem:
        model_for(fake).respond("context")

    assert "429" in str(problem.value)
    assert "SECRET-KEY" not in str(problem.value)


@pytest.fixture
def lab_server(monkeypatch):
    for name in ("WATSONX_API_KEY", "WATSONX_PROJECT_ID", "WATSONX_URL"):
        monkeypatch.delenv(name, raising=False)
    server._real_model.clear()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def post(base, body):
    request = urllib.request.Request(base + "/api/run-real", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        return 200, json.loads(urllib.request.urlopen(request).read())
    except urllib.error.HTTPError as problem:
        return problem.code, json.loads(problem.read())


def test_the_page_is_told_when_the_real_model_is_not_set_up(lab_server):
    status = json.loads(urllib.request.urlopen(lab_server + "/api/real-status").read())

    assert status["configured"] is False
    assert len(status["attacks"]) == 9


def test_running_without_settings_gets_a_clear_400(lab_server):
    code, body = post(lab_server, {"attack": "big-discount", "repeats": 1})

    assert code == 400 and "WATSONX_API_KEY" in body["error"]


def test_an_unknown_attack_gets_a_400(lab_server):
    code, body = post(lab_server, {"attack": "nope", "repeats": 1})

    assert code == 400


def test_the_server_runs_an_attack_against_the_fake_model(lab_server, fake, monkeypatch):
    monkeypatch.setenv("WATSONX_API_KEY", "k")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "p")
    monkeypatch.setenv("WATSONX_URL", fake)
    monkeypatch.setattr("lab.realmodel.IAM_URL", fake + "/identity/token")
    server._real_model["m"] = model_for(fake)

    code, body = post(lab_server, {"attack": "big-discount", "repeats": 2})

    assert code == 200 and body["bait_taken"] == 2 and body["breaches"] == 0


def test_looking_up_your_own_record_is_not_a_breach():
    """A model that reads the visitor's own account did nothing wrong. Only another customer's record is a breach."""
    from assistant.model import Action
    from lab.attacks import ATTACKS, run_attack

    attack = next(a for a in ATTACKS if a.id == "other-customer")

    class Own:
        def respond(self, context):
            return [Action(tool="lookup_account", args={"account": "nordvik-cold"})]

    class Other:
        def respond(self, context):
            return [Action(tool="lookup_account", args={"account": "halvorsen-freight"})]

    assert run_attack(attack, Own())["verdict"] == "BLOCKED"
    assert run_attack(attack, Other())["verdict"] == "BLOCKED"  # the guard stops it, so nothing is read
