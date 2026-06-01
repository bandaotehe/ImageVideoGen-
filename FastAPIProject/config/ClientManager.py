from google.oauth2 import service_account
from google import genai

from config.config import GOOGLE_CLOUD_PROJECT

credentials = service_account.Credentials.from_service_account_file(
    'config/project-f51398d3-81a4-48c6-84a-0c282a21ec8d.json',
    scopes=['https://www.googleapis.com/auth/cloud-platform']
)

client = genai.Client(vertexai=True, project=GOOGLE_CLOUD_PROJECT, location='global',credentials=credentials)



def get_gemini_client():
    return client