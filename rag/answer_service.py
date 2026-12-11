import requests
from env.config import (
    OLLAMA_API_URL,
    MODEL_NAME,
    PDF_QA_PROMPT
)


def generate_answer(question, context):

    prompt = f"""{PDF_QA_PROMPT}
    ### PDF Context:
    {context}

    ### User Question:
    {question}

    ### Final Answer:
    """


    response = requests.post(
        OLLAMA_API_URL,
        json={
            "model": "llama3.2",
            "prompt": prompt,
            "stream": False
        },
        timeout=120
    )

    response.raise_for_status()

    result = response.json()

    return result["response"]