import requests
from bs4 import BeautifulSoup
import csv
import sys
import time
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup
import csv
import sys
import time
from urllib.parse import quote

def crawl_pages(base_url, keyword, max_pages=10, sort_type=None, search_head=None, search_pos=None):
    results = []
    domain = "https://gall.dcinside.com"
    encoded_keyword = quote(keyword)  # 검색어 인코딩

    # --- 공통 파싱 함수 ---
    def parse_posts(soup):
        page_results = []
        posts = soup.select("tr.ub-content[data-no]")
        if not posts:
            return [], True # (결과, 중단 여부)

        for post in posts:
            title_tag = post.select_one("td.gall_tit a")
            if not title_tag: continue
            
            title = title_tag.get_text(strip=True)
            link = title_tag.get("href")

            if not link or "javascript" in link or "coupang" in link or "addc" in link: continue
            if link.startswith("/"): link = domain + link
            
            page_results.append((title, link))
        
        return page_results, False # (결과, 중단 여부)

    # --- 로직 분기: search_pos 유무에 따라 다른 방식 적용 ---

    # 1. '전체 검색' (search_pos가 없는 경우)
    if not search_pos:
        print("[INFO] '전체 검색' 모드로 크롤링을 시작합니다 (page 파라미터 증가).")
        for page in range(1, max_pages + 1):
            url = f"{base_url}&page={page}&s_type=search_subject_memo&s_keyword={encoded_keyword}"
            if sort_type: url += f"&sort_type={sort_type}"
            if search_head: url += f"&search_head={search_head}"

            print(f"[INFO] 크롤링 중 (페이지 {page}): {url}")
            
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
            try:
                response = requests.get(url, headers=headers, timeout=10)
                response.raise_for_status()
            except requests.exceptions.RequestException as e:
                print(f"[ERROR] 페이지 {page} 요청 실패: {e}")
                break

            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, "html.parser")
            
            page_results, should_break = parse_posts(soup)
            results.extend(page_results)

            if should_break:
                print("[INFO] 해당 페이지에 더 이상 게시물이 없어 크롤링을 중단합니다.")
                break
            
            time.sleep(0.5)
    
    # 2. '게시판 내 검색' (search_pos가 있는 경우)
    else:
        print("[INFO] '게시판 내 검색' 모드로 크롤링을 시작합니다 (search_pos 10000씩 감소).")
        current_pos = search_pos
        
        for i in range(max_pages):
            # search_pos가 음수가 되면 의미 없는 값이므로 중단
            if current_pos < 0:
                print(f"[INFO] search_pos가 {current_pos}이 되어 검색을 중단합니다.")
                break

            # &page=1 을 기본으로 추가하여 각 1만 단위 블록의 첫 페이지만 가져옴
            url = f"{base_url}&page=1&s_type=search_subject_memo&s_keyword={encoded_keyword}&search_pos=-{current_pos}"
            if sort_type: url += f"&sort_type={sort_type}"
            if search_head: url += f"&search_head={search_head}"

            print(f"[INFO] 크롤링 중 (search_pos: -{current_pos}): {url}")

            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
            try:
                response = requests.get(url, headers=headers, timeout=10)
                response.raise_for_status()
            except requests.exceptions.RequestException as e:
                print(f"[ERROR] 요청 실패 (search_pos: -{current_pos}): {e}")
                break

            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, "html.parser")
            
            page_results, _ = parse_posts(soup) # 이 모드에선 break 여부 사용 안 함
            results.extend(page_results)
            
            # 다음 페이지를 위해 search_pos 값을 10000 감소
            current_pos -= 10000
            time.sleep(0.5)

    return results


def save_to_csv(data, filename="results.csv"):
    with open(filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["제목", "링크"])
        writer.writerows(data)
    print(f"[INFO] 결과가 '{filename}' 파일로 저장되었습니다.")


