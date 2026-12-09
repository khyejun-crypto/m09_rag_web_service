from pathlib import Path

from m08_embedding.m08_1_embedding_basics import EMBEDDING_MODEL_NAME

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

DOC_PATH = DATA_DIR / "chinese_recipes_1.json"
EMD_PATH = DATA_DIR / "embedding_index.json"
ENV_PATH = BASE_DIR / ".env"


# 쳇봇 기본 정보
CHATBOT_NAME = "중식 레시피 챗봇"
CHATBOT_DESC = "중식 요리 레시피, 필요한 재료, 조리 순서 등을 안내합니다."

#임베딩 설정
EMBEDDING_MODEL_NAME = "gemini-embedding-2"
EMBEDDING_DIMENSION = 768
TOP_K = 3

# 유사도 경계치 (실험을 하면서 변화시켜봅니다.)
# 너무 크면 결과가 안나올 수 있으며, 최소 0.5 이상이여야 함

MIN_SIMILARITY = 0.6

# 생성 모델 설정
GEMINI_MODEL_NAME = "gemini-3.1-flash-lite"
REJECTION_MESSAGE = "제공된 레시피 데이터에서는 확인할 수 없습니다."