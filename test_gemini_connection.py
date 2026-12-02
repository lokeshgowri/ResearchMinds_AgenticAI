from agents import llm

try:
    print("Testing one Gemini request...")

    response = llm.invoke(
        "Reply with exactly: GEMINI WORKING"
    )

    print("SUCCESS!")
    print(response.content)

except Exception as e:
    print("FAILED!")
    print(type(e).__name__)
    print(e)