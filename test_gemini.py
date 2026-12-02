
import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

for attempt in range(1, 4):
    try:
        print(f"Attempt {attempt}/3")

        response = client.interactions.create(
            model="gemini-3.8-flash",
            input="Reply with exactly: GEMINI API WORKING"
        )

        print("SUCCESS!")
        print(response.output_text)
        break

    except errors.ServerError as e:
        print("Temporary server error:", e)

        if attempt == 3:
            print("All attempts failed.")
            break

        wait_time = 2 ** attempt
        print(f"Retrying in {wait_time} seconds...")
        time.sleep(wait_time)

    except Exception as e:
        print("Non-retryable error:", type(e).__name__, e)
        break
