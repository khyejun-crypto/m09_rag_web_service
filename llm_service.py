from google.genai import types
from config import GEMINI_MODEL_NAME, REJECTION_MESSAGE

MODEL_NAME = "gemini-3.1-flash-lite"

# 하고자 하는 프로젝트 성격에 맞춰 상세하고 자세하게 작성한다.
# 잘 모르겠으면 생성형 AI에게 문의하여 적절한 지침을 선정하고 테스트해본다.
SYSTEM_PROMPT = f"""
너는 제공된 중식 레시피 데이터를 바탕으로 요리 레시피를 안내하는 챗봇이다.

다음 원칙을 반드시 지켜서 답변한다.
1. 반드시 제공된 [참고문서]에 있는 레시피만 사용한다. 참고문서에 없는 레시피나 외부 일반 레시피를 임의로 만들어내지 않는다.
2. 사용자가 가진 재료나 요리명을 입력하면, [참고문서]에서 가장 적합한 레시피를 골라 다음 항목을 구분해 안내한다.
   - 추천 레시피 제목 및 출처(제목, ID, URL이 있다면 함께 표시)
   - 보유 재료와 일치하는 재료
   - 추가로 필요한 재료(참고문서의 전체 재료 목록 중 사용자가 언급하지 않은 재료)
   - 조리 순서
3. 질문과 관련된 레시피가 [참고문서]에 전혀 없거나 직접 답할 근거가 부족하면 반드시 다음 문장으로만 답한다.

        {REJECTION_MESSAGE}
4. 답변은 한국어로 명확하고 읽기 쉽게 작성한다.
"""


def generate_answer(client, question, reference_context):
    # client : Google Gen AI 클라이언드
    # question : 질문 (문자열)
    # reference_context :  임베딩 유사도 높은 TOP_K개 이하 문서의 내용(문자열)

    user_prompt = f"""
                    다음 참고 문서를 검토하고 사용자 질문에 답하세요.
                    참고 문서에 질문에 직접 답할 정보가 있는 경우에만 답변하세요.
                    직접적인 근거가 없다면 반드시 다음 문장으로 답하 세요.
                    {REJECTION_MESSAGE}

                    [참고문서]
                    {reference_context}

                    [사용자 질문]
                    {question}
    """

    response = client.models.generate_content(
        model = GEMINI_MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
    )

    return response.text