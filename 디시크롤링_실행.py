"""
[DCinside 갤러리 크롤러 사용 설명서]

이 스크립트는 디시인사이드 갤러리에서 특정 키워드가 포함된 게시글을 검색하고,
그 결과를 CSV 파일로 저장하는 크롤러의 실행 파일입니다.

[실행 방법]
1. 이 스크립트를 실행하면 터미널에 안내가 표시됩니다.
2. 안내에 따라 '검색 타입', '검색어', '페이지 수' 등을 순서대로 입력합니다.
3. 크롤링이 완료되면 결과가 'results_키워드.csv' 형태의 파일로 저장됩니다.

[검색 타입 상세 설명]
1. 전체 검색 (기본값)
   - 갤러리의 모든 게시글을 대상으로 검색합니다.
   - 페이지 이동은 URL의 `&page=N` 파라미터가 1씩 증가하는 단순한 방식입니다.

2. 게시판 내 현재 글부터 검색
   - 현재 갤러리의 가장 최신 게시글 번호를 기준으로, 그 이전 글들만 검색합니다.
   - 페이지 이동은 URL의 `&search_pos=-[번호]` 파라미터를 사용하며, 다음 페이지로 갈 때마다 번호가 `10000`씩 감소하는 DCinside 고유의 방식을 따릅니다.
   - (예: `search_pos=-511787` -> `search_pos=-501787` -> ...)
   - 이 방식은 '전체 검색'보다 훨씬 방대한 과거 게시물까지 탐색할 수 있습니다.

[기타 파라미터]
- 검색어 (keyword): 필수 입력 항목입니다.
- 크롤링할 최대 페이지 수 (max_pages): 각 검색 타입의 페이지 이동을 몇 번 반복할지 결정합니다.
- 정렬 타입 (sort_type): 'recommend'(추천순), 'popular'(개념글) 등.
- 말머리 (search_head): 갤러리별 고유 코드로 특정 말머리만 검색.

[주의사항]
- 과도한 크롤링은 서버에 부하를 주며 IP가 차단될 수 있습니다.
- '게시판 내 검색'은 매우 큰 번호를 다루므로, 예상보다 많은 데이터를 수집할 수 있습니다.
"""
# 디시크롤링.py의 함수들을 가져옵니다.
from 디시크롤링 import crawl_pages, save_to_csv
import requests
from bs4 import BeautifulSoup

def get_latest_post_num(url):
    """
    갤러리 첫 페이지를 요청하여 가장 최신 게시글의 번호를 가져옵니다.
    '게시판 내 검색' 시 search_pos의 초기값으로 사용됩니다.
    """
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # 공지가 아닌 일반 게시물의 번호 태그들을 모두 찾음
        latest_post_tags = soup.select("tr.ub-content:not(.notice) td.gall_num")
        if not latest_post_tags:
            print("[ERROR] Could not find any post number tags.")
            return None

        for tag in latest_post_tags:
            id_str = tag.text.strip()
            if id_str.isdigit():
                return int(id_str) # 첫 번째 유효한 숫자 ID를 반환

        print("[ERROR] No valid (numeric) post ID found on the first page.")
        return None
            
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] 갤러리 페이지를 가져오는 중 오류 발생: {e}")
    except Exception as e:
        print(f"[ERROR] 게시물 번호 분석 중 오류: {e}")
        
    return None

def main():
    """
    사용자로부터 검색어, 페이지 수, 정렬 옵션을 입력받아 크롤링을 수행하고
    결과를 저장하는 메인 실행 함수입니다.
    """
    base_url = "https://gall.dcinside.com/mgallery/board/lists/?id=enban"
    
    print("="*50)
    print("DCinside 갤러리 크롤러")
    print("="*50)

    # --- 사용자 입력 ---
    # 1. 검색 타입
    print("[선택] ▷ 검색 타입을 선택하세요.")
    search_scope = input("   (1: 전체 검색, 2: 게시판 내 현재 글부터 검색 / 기본값: 1): ")
    
    # 2. 검색어
    keyword = input("▷ 검색할 키워드를 입력하세요: ")
    if not keyword:
        print("[ERROR] 키워드는 필수입니다.")
        return

    # 3. 페이지 수
    while True:
        try:
            pages_input = input("▷ 크롤링할 최대 페이지 수를 입력하세요 (기본값: 10): ")
            if not pages_input:
                max_pages = 10
                break
            max_pages = int(pages_input)
            if max_pages <= 0:
                print("[ERROR] 페이지 수는 1 이상의 자연수여야 합니다.")
                continue
            break
        except ValueError:
            print("[ERROR] 숫자로 입력해야 합니다.")
    
    # 4. 정렬 타입 (선택)
    print("\n[선택] ▷ 정렬 타입을 입력하세요 (예: recommend, popular, date)")
    sort_type = input("   (추천순은 'recommend' / 입력하지 않으면 기본 정렬): ")
    
    # 5. 말머리 (선택)
    print("\n[선택] ▷ 검색할 말머리의 숫자 코드를 입력하세요.")
    search_head = input("   (갤러리마다 코드가 다르며, 입력하지 않으면 전체 검색): ")

    # --- search_pos 값 설정 ---
    search_pos = None
    if search_scope == '2':
        print("\n[INFO] '게시판 내 검색'을 위해 최신 글 번호를 가져오는 중...")
        latest_num = get_latest_post_num(base_url)
        if latest_num:
            search_pos = latest_num
            print(f"[INFO] 최신 글 번호({search_pos})를 기준으로 검색을 시작합니다.")
        else:
            print("[WARN] 최신 글 번호를 가져오지 못했습니다. '게시판 내 검색'을 진행할 수 없습니다.")
            return
    
    # --- 크롤링 실행 ---
    print(f"\n[INFO] '{keyword}' 키워드로 최대 {max_pages} 페이지 크롤링을 시작합니다.")
    if sort_type: print(f"[INFO] 정렬: {sort_type}")
    if search_head: print(f"[INFO] 말머리: {search_head}")

    data = crawl_pages(
        base_url,
        keyword,
        max_pages,
        sort_type=sort_type if sort_type else None,
        search_head=search_head if search_head else None,
        search_pos=search_pos
    )

    # --- 결과 처리 ---
    if not data:
        print("\n[INFO] 크롤링된 데이터가 없습니다.")
    else:
        print(f"\n총 {len(data)}개의 게시글을 수집했습니다.")
        for i, (title, link) in enumerate(data[:20], start=1):
            print(f"{i}. {title} -> {link}")

    if data:
        filename_parts = ["results", keyword]
        if sort_type: filename_parts.append(sort_type)
        if search_head: filename_parts.append(f"head_{search_head}")
        
        filename = "_".join(filename_parts) + ".csv"
        
         # 중복 체크
        import os
        import datetime
        counter = 1
        today = datetime.date.today().strftime("%Y-%m-%d")
        # 상대 경로로 하위 폴더 지정
        filepath = os.path.join("crowl", filename)
        os.makedirs("crowl", exist_ok=True)

        while os.path.exists(filepath):
            filepath = os.path.join("crowl", f"{'_'.join(filename_parts)}_{today}_{counter}.csv")
            counter += 1
        
        try:
            save_to_csv(data, filename=filepath)
        except Exception as e :
                print(f"파일을 저장하는 데 오류가 발생했습니다. {e}")
                return


if __name__ == "__main__":
    main()
