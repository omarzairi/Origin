from app.config import Settings


def test_settings_have_knowledge_service_url():
    s = Settings(_env_file=None)
    assert s.knowledge_service_url == "http://localhost:8002"
