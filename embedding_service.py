import json
import time


from google import genai
from google.genai import types

from config import EMBEDDING_DIMENSION, EMBEDDING_MODEL_NAME, EMD_PATH

# 웹페이에서 입력받은 질문에 과업을 의미하는 task를 붙여서 의도를 명확하게 한다.
def prepare_question_for_embedding(question):
    return f"task: question answering | query: {question}"

# 지식에 담겨있는 문서에서 title과 content만 추출하여 문자열로 만듦
# 실제 서비스에서는 중요한 정보를 선별하여 만드는 방식도 있고
# -> 보다 정확할 수 있으나, 선병하지 않은 정보에는 답할 수가 없다.
# 문서 전체를 넣는 것도 방법이다.
# -> 다양한 질문에 대답을 할 수 있겠으나 정확도가 떨어질 수 있다.
def prepare_document_for_embedding(document):
    title = document.get("title", "제목 없음")
    summary = document.get("summary", "")

    # 리스트로 되어 있는 재료와 조리법을 문자열로 합침
    ingredients = ", ".join(document.get("ingredients", []))
    steps = "\n".join(document.get("steps", []))

    content = f"요약: {summary}\n재료: {ingredients}\n조리법:\n{steps}"
    return f"title: {title} | text: {content}"

# 임의의 text(질문, 지식의 문서도 될 수 있음)를 임베딩 벡터로 변환
def create_embedding(client,text):
    result = client.models.embed_content(
        model = EMBEDDING_MODEL_NAME, contents = text,
        config = types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION)
    )
    embedding = result.embeddings[0].values
    return embedding



# return 값에 해당하는 doc_index는
#prepare_document_for_embedding에서 추출한 특정 지식(문서)의 특정 내용과
#그것을 EMBEDDING_MODEL로 임베딩한 벡터의 정보가 들어가 있다.
def create_document_index(client, docs):
    doc_index = []
    print("\n=== 문서 임베딩 생성 ===")
    for index, doc in enumerate(docs, start=1):
        # 45개마다 65초 쉬어서 분당 토큰 한도(30,000 TPM) 리셋
        if index > 1 and (index - 1) % 45 == 0:
            print("\n[분당 토큰 한도 보호] 65초 대기 중...")
            time.sleep(65)

        doc_id = doc["id"]
        title = doc.get("title", "(제목 없음)")
        doc_text = prepare_document_for_embedding(doc)
        print(f"{index}/{len(docs)} {doc_id} / {title}")
        doc_embedding = create_embedding(client, doc_text)
        doc_index.append(
            {"document": doc, "embedding": doc_embedding}
        )
    print("\n=== 문서 임베딩 생성 완료 ===")
    return doc_index

#doc_index를 파일로 저장한다
def save_document_index(doc_index):
    index_data = {
        "embedding_model": EMBEDDING_MODEL_NAME,
        "embedding_dimension": EMBEDDING_DIMENSION,
        "items": doc_index
    }

    with open(EMD_PATH, "w", encoding="utf-8") as f:
        json.dump(index_data, f, ensure_ascii=False)

    print("임베딩 인덱스를 저장했습니다. ", EMD_PATH)

#지식을 임베딩 벡터로 표현한 json을 불러오기

def load_saved_index():
    with open(EMD_PATH, "r", encoding="utf-8") as f:
        index_data = json.load(f)
    return index_data

def load_or_create_doc_index(client, docs):
    if EMD_PATH.exists(): #임베딩 벡터 파일이 있는 경우
        print("저장된 임베딩 인덱스를 발견했습니다.")
        index_data = load_saved_index()
        #현재 소스코드의 EMBEDDING_MODEL_NAME나 EMBEDDING_DIMENSION이 다를 경우
        # 사용자에게 경고를 주거나, 다시 행성할 수 있다.
        return index_data["items"]
    doc_index = create_document_index(client, docs)
    save_document_index(doc_index)
    return doc_index