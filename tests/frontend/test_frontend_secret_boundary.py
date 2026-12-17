from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_FILES = [
    ROOT / "frontend" / "app.py",
    ROOT / "frontend" / "pages" / "1_Submit_Incident.py",
    ROOT / "frontend" / "pages" / "2_AI_Investigation.py",
    ROOT / "frontend" / "pages" / "3_Memory_Explorer.py",
    ROOT / "frontend" / "services" / "api_client.py",
]


def test_frontend_does_not_load_backend_env_file_or_read_provider_secrets():
    for path in FRONTEND_FILES:
        source = path.read_text(encoding="utf-8")
        assert "load_dotenv" not in source
        assert "GROQ_API_KEY" not in source
        assert "HINDSIGHT_API_KEY" not in source
        assert "HINDSIGHT_TECHNOVA_BANK_ID" not in source
        assert "HINDSIGHT_CLOUDWORKS_BANK_ID" not in source
