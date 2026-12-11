import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(__file__)

load_dotenv(os.path.join(BASE_DIR, "api.env"))
load_dotenv(os.path.join(BASE_DIR, "prompt.env"))

OLLAMA_API_URL = os.getenv("OLLAMA_API_URL")
MODEL_NAME = os.getenv("MODEL_NAME")
PDF_QA_PROMPT = os.getenv("PDF_QA_PROMPT")
BACKEND_API_URL = os.getenv("BACKEND_API_URL")
DATABASE_API = os.getenv("DATABASE_URL")