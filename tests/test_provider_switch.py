"""Provider selection must isolate credentials, models and endpoints."""
from types import SimpleNamespace

import pytest

from dvsynq.ai.agent import Agent
from dvsynq.ai.llm import LLMClient, LLMError, rank_models
from dvsynq.config import Store, PROVIDER_DEFAULT_URLS, PROVIDER_ENV_KEYS


@pytest.mark.parametrize("provider", PROVIDER_DEFAULT_URLS)
def test_draft_isolation(tmp_path, provider, monkeypatch):
    for env in PROVIDER_ENV_KEYS.values():
        monkeypatch.delenv(env, raising=False)
    st = Store(tmp_path)
    st.update_settings({"ai": {"provider": "openrouter", "model": "moonshotai/kimi-k3.1-pro",
                                "api_key": "router-secret", "base_url": "https://router.example/v1"}})
    agent = Agent.__new__(Agent)
    agent.app = SimpleNamespace(store=st)
    draft = {"provider": provider, "api_key": " test-key ", "model": "lab-model",
             "base_url": "http://localhost:1234/v1/"}
    client = agent.client(draft)
    assert (client.provider, client.model, client.api_key) == (provider, "lab-model", "test-key")
    assert st.ai_api_key() == "router-secret"
    assert st.ai_base_url() == "https://router.example/v1"
    if provider == "openrouter":
        return
    ai = st.update_settings({"ai": {"provider": provider}})["ai"]
    assert not ai["has_key"] and "kimi" not in ai["model"]
    assert st.ai_base_url() == PROVIDER_DEFAULT_URLS[provider]
    st.update_settings({"ai": draft})
    st.update_settings({"ai": {"provider": "openrouter"}})
    assert st.ai_api_key() == "router-secret"
    assert st.ai_base_url() == "https://router.example/v1"
    st = Store(tmp_path)
    saved = st.update_settings({"ai": {"provider": provider}})
    assert st.ai_api_key() == "test-key"
    assert saved["ai"]["model"] == "lab-model"
    assert st.ai_base_url() == "http://localhost:1234/v1"
    assert "test-key" not in str(saved) + (tmp_path / "dvsynq.yaml").read_text(encoding="utf-8")


def test_old_openai_slug_and_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "example")
    st = Store(tmp_path)
    st.update_settings({"ai": {"provider": "openai", "model": "moonshotai/kimi-k3.1-pro"}})
    st = Store(tmp_path)
    assert st.settings["ai"]["model"].startswith("gpt-")
    assert st.public_settings()["ai"]["key_source"] == "env"
    assert st.ai_api_key() == "example"


def test_tags_and_auth_errors():
    models = [{"id": "qwen2.5:7b", "tools": True}]
    assert rank_models(models, provider="ollama") == ["qwen2.5:7b"]
    assert not rank_models(models)
    client = LLMClient("openai", "https://api.openai.com/v1", "secret", "gpt-5")
    body = client._oa_body([], None, 100)
    assert "temperature" not in body and body["max_completion_tokens"] == 100
    with pytest.raises(LLMError, match="openai HTTP 401") as err:
        client._check(401, "secret")
    assert "secret" not in str(err.value)


def test_unavailable_provider_on_upgrade_and_restore(tmp_path):
    from dvsynq import backup
    import yaml

    stale = {"provider": "retired", "model": "obsolete", "base_url": "https://example.invalid",
             "retired_tools": True, "mode": "readonly",
             "profiles": {"retired": {"model": "obsolete"}, "gemini": {"model": "my-model"}}}
    path = tmp_path / "dvsynq.yaml"
    path.write_text(yaml.safe_dump({"ai": stale}), encoding="utf-8")
    store = Store(tmp_path)
    assert "retired" not in path.read_text(encoding="utf-8")
    doc = backup.build(store)
    doc["settings"]["ai"] = stale
    backup.apply(store, doc)
    for st in (store, Store(tmp_path)):
        ai = st.public_settings()["ai"]
        assert ai["provider"] == "custom" and not ai["effective_base_url"]
        assert ai["mode"] == "readonly" and ai["model"] == "auto"
        assert set(ai["profiles"]) == set(PROVIDER_DEFAULT_URLS)
        assert ai["profiles"]["gemini"]["model"] == "my-model"
        assert "retired" not in str(backup.build(st))
        with pytest.raises(ValueError, match="Unknown AI provider"):
            st.update_settings({"ai": {"provider": "retired"}})
