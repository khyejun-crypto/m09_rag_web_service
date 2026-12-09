import json
from pathlib import Path

# 1. 원본 파일 경로 및 저장할 파일 경로 설정
DATA_DIR = Path(__file__).resolve().parent / "data"
INPUT_PATH = DATA_DIR / "chinese_recipes_11.json"
OUTPUT_PATH = DATA_DIR / "chinese_recipes_clean.json"

with open(INPUT_PATH, "r", encoding="utf-8") as f:
    raw_recipes = json.load(f)

cleaned_recipes = []

for idx, item in enumerate(raw_recipes, start=1):
    ingredients = item.get("Ingredients")
    steps = item.get("Cooking Steps")

    # 재료나 조리법이 리스트가 아니거나 비어있으면 제외
    if not isinstance(ingredients, list) or len(ingredients) == 0:
        continue
    if not isinstance(steps, list) or len(steps) == 0:
        continue

    # 챗봇에 꼭 필요한 필드만 깔끔하게 추려서 저장
    cleaned_recipes.append({
        "id": f"recipe_{idx}",
        "title": item.get("Recipe Title", "").strip(),
        "summary": item.get("Summary", "").strip(),
        "servings": item.get("Servings", "").strip(),
        "ingredients": ingredients,
        "steps": steps,
        "url": item.get("Recipe URL", "").strip(),
    })

with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump(cleaned_recipes, f, ensure_ascii=False, indent=2)

print(f"정제 완료: 원본 {len(raw_recipes)}개 -> 정제 후 {len(cleaned_recipes)}개")
print(f"저장 위치: {OUTPUT_PATH}")