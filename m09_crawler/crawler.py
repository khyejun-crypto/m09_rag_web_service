import json
import os
import random
import re
import time
import urllib3
import requests
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_MOBILE_URL = "https://m.10000recipe.com"
BASE_PC_URL = "https://www.10000recipe.com"
PC_LIST_URL = "https://www.10000recipe.com/recipe/list.html"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://www.10000recipe.com/",
}


def get_next_output_path(directory: str, base_name: str = "chinese_recipes", ext: str = ".json") -> str:
    idx = 1
    while True:
        filename = f"{base_name}_{idx}{ext}"
        full_path = os.path.join(directory, filename)
        if not os.path.exists(full_path):
            return full_path
        idx += 1


def clean_text(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def extract_number_str(text: str) -> str:
    if not text:
        return ""
    match = re.search(r"[\d,.]+", str(text))
    return match.group(0) if match else ""


def get_recipe_links_from_list(session: requests.Session, keyword: str, page: int) -> list[str]:
    params = {
        "q": keyword,
        "order": "reco",
        "page": page,
    }
    try:
        res = session.get(PC_LIST_URL, params=params, headers=HEADERS, timeout=15, verify=False)
        res.raise_for_status()
        print(f"[요청 URL] {res.url}")
    except requests.RequestException as e:
        print(f"[목록 요청 실패] page={page} | 에러: {e}")
        return []

    soup = BeautifulSoup(res.text, "lxml")
    recipe_ids = []

    for a_tag in soup.select("a.common_sp_link, ul.common_sp_list_ul li a[href*='/recipe/']"):
        href = a_tag.get("href", "")
        match = re.search(r"/recipe/(\d+)", href)
        if match:
            r_id = match.group(1)
            if r_id not in recipe_ids:
                recipe_ids.append(r_id)

    if not recipe_ids:
        for a_tag in soup.select("a[href*='/recipe/']"):
            href = a_tag.get("href", "")
            match = re.search(r"^/recipe/(\d+)$", href)
            if match:
                r_id = match.group(1)
                if r_id not in recipe_ids:
                    recipe_ids.append(r_id)

    print(f"-> {page}페이지에서 발견된 레시피 수: {len(recipe_ids)}개")
    return [f"{BASE_MOBILE_URL}/recipe/{r_id}" for r_id in recipe_ids]


def parse_json_ld(soup: BeautifulSoup) -> dict:
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            raw = script.string
            if not raw:
                continue
            data = json.loads(raw)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get("@type") == "Recipe":
                        return item
            elif isinstance(data, dict) and data.get("@type") == "Recipe":
                return data
        except (json.JSONDecodeError, TypeError):
            continue
    return {}


def parse_recipe_detail(session: requests.Session, recipe_url: str) -> dict | None:
    try:
        res = session.get(recipe_url, headers=HEADERS, timeout=15, verify=False)
        res.raise_for_status()
    except requests.RequestException as e:
        print(f"[상세 요청 실패] {recipe_url} | 에러: {e}")
        return None

    soup = BeautifulSoup(res.text, "lxml")
    ld = parse_json_ld(soup)

    title = ""
    if ld.get("name"):
        title = clean_text(str(ld["name"]))
    if not title:
        title_el = soup.select_one(".view2_summary h3, .view_tit, h3")
        title = clean_text(title_el.get_text()) if title_el else ""

    author = ""
    if isinstance(ld.get("author"), dict):
        author = clean_text(str(ld["author"].get("name", "")))
    if not author:
        author_el = soup.select_one(".user_info2_name, .view_writer, .writer_name")
        author = clean_text(author_el.get_text()) if author_el else ""

    summary = ""
    if ld.get("description"):
        summary = clean_text(str(ld["description"]))
    if not summary:
        summary_el = soup.select_one(".view2_summary_in, #recipeIntro, .view_summary")
        summary = clean_text(summary_el.get_text()) if summary_el else ""

    servings_el = soup.select_one(".view2_summary_info1, .info_servings")
    time_el = soup.select_one(".view2_summary_info2, .info_time")
    diff_el = soup.select_one(".view2_summary_info3, .info_diff")

    servings = clean_text(servings_el.get_text()) if servings_el else clean_text(str(ld.get("recipeYield", "")))
    cooking_time = clean_text(time_el.get_text()) if time_el else ""
    difficulty = clean_text(diff_el.get_text()) if diff_el else ""

    ingredients = []
    ingre_items = soup.select("#divConfirmedMaterialArea li, .ready_ingre3 li, .cont_ingre2 li")
    for li in ingre_items:
        for btn in li.select("a, button, span.ingre_unit_btn"):
            btn.decompose()
        item_text = clean_text(li.get_text(" ", strip=True))
        if item_text:
            ingredients.append(item_text)

    if not ingredients and isinstance(ld.get("recipeIngredient"), list):
        ingredients = [clean_text(str(i)) for i in ld["recipeIngredient"] if clean_text(str(i))]

    cooking_steps = []
    step_items = soup.select(".view_step_cont .media-body, .view_step .step_list li, [id^='stepdescr']")
    for idx, step_el in enumerate(step_items, start=1):
        step_text = clean_text(step_el.get_text(" ", strip=True))
        if step_text:
            cooking_steps.append(f"{idx}. {step_text}")

    if not cooking_steps and isinstance(ld.get("recipeInstructions"), list):
        for idx, inst in enumerate(ld["recipeInstructions"], start=1):
            text_val = inst.get("text", "") if isinstance(inst, dict) else str(inst)
            if clean_text(text_val):
                cooking_steps.append(f"{idx}. {clean_text(text_val)}")

    view_el = soup.select_one(".view_cate_num .hit, .hit, .view_cnt")
    view_count = extract_number_str(view_el.get_text()) if view_el else ""

    rating_score = ""
    num_reviews = ""
    agg = ld.get("aggregateRating")
    if isinstance(agg, dict):
        rating_score = str(agg.get("ratingValue", "")).strip()
        num_reviews = str(agg.get("reviewCount", "")).strip()

    if not num_reviews:
        rev_el = soup.select_one(".view_reply .tit span, #reviewTab span, .reply_cnt")
        num_reviews = extract_number_str(rev_el.get_text()) if rev_el else ""

    scrap_el = soup.select_one("#btnActScrap span, .scrap_cnt, .view2_btn .scrap")
    scrap_count = extract_number_str(scrap_el.get_text()) if scrap_el else ""

    if not view_count or not scrap_count:
        pc_url = recipe_url.replace(BASE_MOBILE_URL, BASE_PC_URL)
        try:
            pc_res = session.get(pc_url, headers=HEADERS, timeout=15, verify=False)
            if pc_res.status_code == 200:
                pc_soup = BeautifulSoup(pc_res.text, "lxml")
                if not view_count:
                    pc_hit = pc_soup.select_one(".view_cate_num .hit")
                    view_count = extract_number_str(pc_hit.get_text()) if pc_hit else ""
                if not scrap_count:
                    pc_scrap = pc_soup.select_one("#btnActScrap span")
                    scrap_count = extract_number_str(pc_scrap.get_text()) if pc_scrap else ""
                if not num_reviews:
                    pc_rev = pc_soup.select_one(".view_reply .tit span")
                    num_reviews = extract_number_str(pc_rev.get_text()) if pc_rev else ""
        except requests.RequestException:
            pass

    return {
        "Recipe Title": title or "",
        "Author": author or "",
        "Summary": summary or "",
        "Servings": servings or "",
        "Cooking Time": cooking_time or "",
        "Difficulty": difficulty or "",
        "Ingredients": ingredients if ingredients else "",
        "Cooking Steps": cooking_steps if cooking_steps else "",
        "View Count": view_count or "",
        "Rating Score": rating_score or "",
        "Number of Reviews": num_reviews or "",
        "Scrap Count": scrap_count or "",
        "Recipe URL": recipe_url or "",
    }


def crawl_recipes(keyword: str = "중식", start_page: int = 1, end_page: int = 5, output_file: str = "chinese_recipes_11.json"):
    print(f"이번 실행 저장 파일: {output_file}")
    session = requests.Session()
    results = []
    visited_urls = set()

    for page in range(start_page, end_page + 1):
        print(f"\n=== [{keyword}] {page}페이지 목록 수집 중... ===")
        links = get_recipe_links_from_list(session, keyword, page)

        if not links:
            print(f"{page}페이지에서 레시피 링크를 찾지 못했습니다.")
            break

        for link in links:
            if link in visited_urls:
                continue
            visited_urls.add(link)

            recipe_data = parse_recipe_detail(session, link)
            if recipe_data and recipe_data["Recipe Title"]:
                results.append(recipe_data)
                print(f"[수집 성공 ({len(results)}번째)] {recipe_data['Recipe Title']} ({link})")

                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(results, f, ensure_ascii=False, indent=2)
            else:
                print(f"[파싱 실패] {link}")

            time.sleep(random.uniform(1.0, 2.0))

    print(f"\n수집 완료! 총 {len(results)}개의 레시피가 저장되었습니다.")
    print(f"저장 경로: {output_file}")


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    save_path = get_next_output_path(current_dir, base_name="chinese_recipes", ext=".json")

    crawl_recipes(
        keyword="중식",
        start_page=1,
        end_page=5,
        output_file=save_path
    )