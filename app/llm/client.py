from openai import OpenAI
from fastapi import HTTPException


def generate_answer(
    api_key: str,
    model: str,
    base_url: str | None,
    system_prompt: str,
    user_message: str
) -> str:
    """
    Генерирует ответ через любой OpenAI-совместимый API.
    """
    try:
        client = OpenAI(
            api_key=api_key,
            base_url=base_url or "https://api.openai.com/v1"
        )

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.3
        )

        return response.choices[0].message.content.strip()

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Ошибка LLM: {str(e)}"
        )
