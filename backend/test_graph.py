import os
import sys
from dotenv import load_dotenv
load_dotenv()
from agents.graph import app as agent_app

sys.path.append(os.path.dirname(__file__))

if not os.environ.get("GOOGLE_API_KEY"):
    print("Warning: GOOGLE_API_KEY not set in test script. You may need to set it in .env")

initial_state = {
    "make": "Toyota",
    "model": "Camry",
    "year": 2024,
    "car_info": "",
    "email_copy": "",
    "social_media_copy": "",
    "web_copy": ""
}

try:
    print("Invoking graph...")
    result = agent_app.invoke(initial_state)
    print("Success")
except Exception as e:
    import traceback
    traceback.print_exc()
