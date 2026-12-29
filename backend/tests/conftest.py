import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Tests must never use the real key or database in backend/.env. The environment wins over that file.
os.environ["OPENROUTER_API_KEY"] = ""
os.environ["SUPABASE_URL"] = "http://localhost:54321"
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = "replace-me"
