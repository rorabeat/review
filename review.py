from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import time
import sys
import threading

class LoadingIndicator:
    """진행 상황을 표시하는 클래스"""
    def __init__(self):
        self.stop_flag = False
        self.thread = None
    
    def start(self, message):
        """진행 표시자 시작"""
        self.stop_flag = False
        self.thread = threading.Thread(target=self._animate, args=(message,), daemon=True)
        self.thread.start()
    
    def stop(self):
        """진행 표시자 중지"""
        self.stop_flag = True
        if self.thread:
            self.thread.join(timeout=0.5)
        sys.stdout.write('\r' + ' ' * 80 + '\r')  # 현재 줄 지우기
        sys.stdout.flush()
    
    def _animate(self, message):
        """애니메이션 표시"""
        dots = 0
        while not self.stop_flag:
            dots = (dots + 1) % 4
            loading_text = message + '.' * dots + ' ' * (3 - dots)
            sys.stdout.write('\r' + loading_text)
            sys.stdout.flush()
            time.sleep(0.5)

def get_reviews_from_page(driver, review_container):
    """현재 페이지에서 리뷰 텍스트를 추출하는 함수"""
    review_elements = review_container.find_elements(By.CSS_SELECTOR, 'div.comment_text')
    reviews = []
    
    for review_element in review_elements:
        review_text = review_element.text.strip()
        if review_text:  # 빈 리뷰가 아닌 경우만 추가
            reviews.append(review_text)
    
    return reviews

def get_last_page_number(driver):
    """마지막 페이지 번호를 찾는 함수"""
    try:
        pagination_xpath = '//*[@id="ReviewList1"]/div[3]/div[2]/div/div[2]/div'
        pagination = driver.find_element(By.XPATH, pagination_xpath)
        
        # 방법 1: data-role="last"인 요소의 텍스트 사용
        try:
            last_page_element = pagination.find_element(By.CSS_SELECTOR, 'a[data-role="last"]')
            last_page_text = last_page_element.text.strip()
            if last_page_text.isdigit():
                return int(last_page_text)
        except:
            pass
        
        # 방법 2: 모든 페이지 번호 중 최대값 찾기
        try:
            page_numbers = pagination.find_elements(By.CSS_SELECTOR, 'a.btn_page_num')
            max_page = 1
            for page_num in page_numbers:
                text = page_num.text.strip()
                if text.isdigit():
                    max_page = max(max_page, int(text))
            if max_page > 1:
                return max_page
        except:
            pass
        
        # 방법 3: data-index로 계산 (마지막 data-index 찾기)
        try:
            page_numbers = pagination.find_elements(By.CSS_SELECTOR, 'a.btn_page_num')
            max_index = -1
            for page_num in page_numbers:
                data_index = page_num.get_attribute('data-index')
                if data_index and data_index.isdigit():
                    max_index = max(max_index, int(data_index))
            if max_index >= 0:
                return max_index + 1  # data-index는 0부터 시작
        except:
            pass
        
    except Exception as e:
        print(f"마지막 페이지 번호 찾기 실패: {e}, 기본값 1 사용")
    
    return 1  # 기본값

def click_next_page(driver, current_page, last_page):
    """다음 페이지로 이동하는 함수"""
    if current_page >= last_page:
        return False
    
    try:
        pagination_xpath = '//*[@id="ReviewList1"]/div[3]/div[2]/div/div[2]/div'
        pagination = driver.find_element(By.XPATH, pagination_xpath)
        
        next_page = current_page + 1
        
        # 방법 1: 페이지 번호 텍스트로 찾기
        try:
            next_page_button = pagination.find_element(By.XPATH, f'.//a[contains(@class, "btn_page_num") and text()="{next_page}"]')
            if next_page_button and next_page_button.is_displayed():
                driver.execute_script("arguments[0].scrollIntoView(true);", next_page_button)
                time.sleep(0.5)
                driver.execute_script("arguments[0].click();", next_page_button)
                time.sleep(2)
                return True
        except:
            pass
        
        # 방법 2: data-index로 찾기 (data-index는 0부터 시작)
        try:
            next_page_button = pagination.find_element(By.XPATH, f'.//a[@data-index="{next_page - 1}"]')
            if next_page_button and next_page_button.is_displayed():
                driver.execute_script("arguments[0].scrollIntoView(true);", next_page_button)
                time.sleep(0.5)
                driver.execute_script("arguments[0].click();", next_page_button)
                time.sleep(2)
                return True
        except:
            pass
        
        # 방법 3: 다음 버튼 클릭
        try:
            next_button = pagination.find_element(By.CSS_SELECTOR, 'button.btn_page.next:not([disabled])')
            if next_button:
                driver.execute_script("arguments[0].scrollIntoView(true);", next_button)
                time.sleep(0.5)
                driver.execute_script("arguments[0].click();", next_button)
                time.sleep(2)
                return True
        except:
            pass
        
        print(f"페이지 {next_page}로 이동할 수 없습니다.")
        return False
        
    except Exception as e:
        print(f"다음 페이지로 이동 실패: {e}")
        return False

def crawl_reviews(url):
    # Chrome 옵션 설정
    chrome_options = Options()
    chrome_options.add_argument('--headless')  # 브라우저 창을 띄우지 않음
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # User-Agent 설정
    chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    all_reviews = []  # 모든 리뷰를 저장할 리스트
    
    try:
        # 드라이버 초기화
        driver = webdriver.Chrome(options=chrome_options)
        driver.implicitly_wait(10)
        
        # 진행 표시자 초기화
        indicator = LoadingIndicator()
        
        # 페이지 로드
        print(f"페이지 로딩 중: {url}")
        indicator.start("페이지 로딩 중")
        driver.get(url)
        
        # 페이지가 완전히 로드될 때까지 대기
        time.sleep(3)
        indicator.stop()
        print("✓ 페이지 로딩 완료")
        
        # 버튼 찾기 및 클릭
        try:
            button_xpath = '//*[@id="ReviewList1"]/div[3]/div[1]/ul/li[1]/button'
            indicator.start("리뷰 탭 버튼 찾는 중")
            button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, button_xpath))
            )
            indicator.stop()
            print("✓ 리뷰 탭 버튼 찾기 완료")
            
            indicator.start("리뷰 탭 버튼 클릭 중")
            button.click()
            indicator.stop()
            print("✓ 리뷰 탭 버튼 클릭 완료")
            
            indicator.start("리뷰 내용 로딩 중")
            time.sleep(2)  # 리뷰 내용이 로드될 때까지 대기
            indicator.stop()
            print("✓ 리뷰 내용 로딩 완료")
        except Exception as e:
            indicator.stop()
            print(f"⚠ 버튼 클릭 중 오류 발생: {e}")
            # 버튼이 없어도 계속 진행 (이미 리뷰가 표시되어 있을 수 있음)
        
        # 리뷰 영역 찾기
        try:
            review_container_xpath = '//*[@id="ReviewList1"]/div[3]/div[2]'
            indicator.start("리뷰 컨테이너 찾는 중")
            review_container = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, review_container_xpath))
            )
            indicator.stop()
            print("✓ 리뷰 컨테이너 찾기 완료")
            
            # 마지막 페이지 번호 찾기
            indicator.start("마지막 페이지 번호 확인 중")
            last_page = get_last_page_number(driver)
            indicator.stop()
            print(f"✓ 총 {last_page}페이지의 리뷰를 수집합니다.\n")
            print("=" * 80)
            
            # 각 페이지를 순회하면서 리뷰 수집
            current_page = 1
            
            while current_page <= last_page:
                print(f"\n[페이지 {current_page}/{last_page} 수집 중...]")
                
                # 현재 페이지의 리뷰 추출
                indicator.start(f"페이지 {current_page} 리뷰 추출 중")
                page_reviews = get_reviews_from_page(driver, review_container)
                indicator.stop()
                all_reviews.extend(page_reviews)
                
                print(f"✓ 페이지 {current_page}에서 {len(page_reviews)}개의 리뷰를 찾았습니다.")
                
                # 다음 페이지로 이동
                if current_page < last_page:
                    indicator.start(f"페이지 {current_page + 1}로 이동 중")
                    if not click_next_page(driver, current_page, last_page):
                        indicator.stop()
                        print(f"⚠ 페이지 {current_page + 1}로 이동할 수 없습니다. 크롤링을 종료합니다.")
                        break
                    indicator.stop()
                    print(f"✓ 페이지 {current_page + 1}로 이동 완료")
                    
                    # 페이지 로드 대기
                    time.sleep(1.5)
                    
                    # 리뷰 컨테이너 다시 찾기 (페이지가 바뀌었으므로)
                    indicator.start("리뷰 컨테이너 다시 찾는 중")
                    try:
                        review_container = WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located((By.XPATH, review_container_xpath))
                        )
                    except:
                        review_container = driver.find_element(By.XPATH, review_container_xpath)
                    indicator.stop()
                
                current_page += 1
            
            # 모든 리뷰 출력
            print("\n" + "=" * 80)
            print(f"✓ 총 {len(all_reviews)}개의 리뷰를 추출했습니다.")
            
            # 검증: 중복 제거 및 빈 리뷰 확인
            unique_reviews = []
            seen = set()
            for review in all_reviews:
                if review and review not in seen:
                    unique_reviews.append(review)
                    seen.add(review)
            
            if len(unique_reviews) != len(all_reviews):
                print(f"⚠ 중복 리뷰 {len(all_reviews) - len(unique_reviews)}개가 발견되었습니다.")
                print(f"  → 중복 제거 후: {len(unique_reviews)}개")
            
            # 페이지별 리뷰 개수 요약
            print(f"\n[페이지별 요약]")
            print(f"  - 총 페이지: {last_page}페이지")
            print(f"  - 추출된 리뷰: {len(all_reviews)}개")
            if len(unique_reviews) != len(all_reviews):
                print(f"  - 중복 제거 후: {len(unique_reviews)}개")
            print("=" * 80)
            
            indicator.start("리뷰 출력 중")
            for idx, review_text in enumerate(all_reviews, 1):
                if idx % 10 == 0:  # 10개마다 진행 상황 업데이트
                    indicator.stop()
                    print(f"  ({idx}/{len(all_reviews)} 리뷰 출력 중...)")
                    indicator.start("리뷰 출력 중")
                
                print(f"\n[리뷰 {idx}]")
                print(review_text)
                print("-" * 80)
            
            indicator.stop()
            print("\n" + "=" * 80)
            print(f"✓ 총 {len(all_reviews)}개의 리뷰를 추출했습니다.")
            
        except Exception as e:
            print(f"리뷰 추출 중 오류 발생: {e}")
            # 대체 방법: 전체 페이지에서 comment_text 찾기
            try:
                review_elements = driver.find_elements(By.CSS_SELECTOR, 'div.comment_text')
                print(f"\n대체 방법으로 {len(review_elements)}개의 리뷰를 찾았습니다.\n")
                for idx, review_element in enumerate(review_elements, 1):
                    review_text = review_element.text.strip()
                    if review_text:
                        all_reviews.append(review_text)
                        print(f"\n[리뷰 {idx}]")
                        print(review_text)
                        print("-" * 80)
            except Exception as e2:
                print(f"대체 방법도 실패: {e2}")
        
    except Exception as e:
        print(f"오류 발생: {e}")
    finally:
        # 브라우저 종료
        if 'driver' in locals():
            driver.quit()
            print("\n브라우저를 종료했습니다.")

if __name__ == "__main__":
    url = "https://product.kyobobook.co.kr/detail/S000213456310"
    crawl_reviews(url)

