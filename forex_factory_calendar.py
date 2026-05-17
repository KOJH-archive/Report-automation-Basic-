# -*- coding: utf-8 -*-
"""
포렉스 팩토리(Forex Factory) 실시간 경제 지표 캘린더 수집 및 KST 변환기
- 작성자: Antigravity
- 설계 철학: 의존성 제로(표준 라이브러리 기반), 지능형 로컬 캐싱(Rate Limit 우회), KST(UTC+9) 정밀 변환
"""

import os
import sys
import json
import urllib.request
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET

# 윈도우 콘솔 UTF-8 한글 출력 강제 설정
try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    pass

# ==========================================
# 1. 설정 및 글로벌 변수
# ==========================================
XML_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.xml"
CACHE_FILE = "forex_factory_calendar.xml"
CACHE_EXPIRE_HOURS = 12  # 로컬 캐시 유효 시간 (12시간)
OUTPUT_EXCEL = "forex_factory_calendar.xlsx"
OUTPUT_CSV = "forex_factory_calendar.csv"

# 영향력(Impact) 한글화 및 시각적 매핑
IMPACT_MAPPING = {
    "High": "높음 (🔴)",
    "Medium": "보통 (🟡)",
    "Low": "낮음 (🟢)",
    "Holiday": "휴일 (⚪)"
}

# 브라우저처럼 보이도록 헤더 설정 (차단 방지)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
}

# ==========================================
# 2. 실시간 XML 데이터 다운로드 & 캐싱 로직
# ==========================================
def fetch_xml_with_cache() -> str:
    """
    지능형 로컬 캐싱을 결합하여 포렉스 팩토리 XML 데이터를 가져옵니다.
    최근 12시간 내에 다운로드된 캐시가 있으면 인터넷 요청 없이 로컬 파일을 재사용합니다.
    """
    # 1. 로컬 캐시 유효성 검사
    if os.path.exists(CACHE_FILE):
        mtime = datetime.fromtimestamp(os.path.getmtime(CACHE_FILE))
        age = datetime.now() - mtime
        if age < timedelta(hours=CACHE_EXPIRE_HOURS):
            print(f"[정보] 로컬 캐시 파일이 존재합니다. (최종 수정: {mtime.strftime('%Y-%m-%d %H:%M:%S')})")
            print(f"      -> {age.seconds // 3600}시간 전 캐시 데이터를 재사용합니다. (네트워크 요청 생략)")
            return CACHE_FILE

    # 2. 웹 서버 호출 시도
    print(f"[네트워크] 포렉스 팩토리 실시간 피드에 접속합니다: {XML_URL}")
    try:
        req = urllib.request.Request(XML_URL, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as response:
            xml_data = response.read()
            
            # 수집 성공 시 로컬 캐시로 저장
            with open(CACHE_FILE, "wb") as f:
                f.write(xml_data)
            print("[네트워크] 최신 경제지표 XML 데이터 다운로드 완료 및 로컬 캐싱 성공!")
            return CACHE_FILE
            
    except Exception as e:
        print(f"[경고] 최신 XML 데이터를 가져오는 중 오류가 발생했습니다: {e}")
        
        # 네트워크 실패 시 백업용으로 기존 로컬 캐시 파일이 있으면 활용
        if os.path.exists(CACHE_FILE):
            print("[경고] 네트워크가 불안정하여 기존에 다운로드된 예전 캐시 파일을 사용합니다.")
            return CACHE_FILE
        else:
            raise RuntimeError("온라인 데이터를 가져올 수 없으며, 로컬 캐시 파일도 존재하지 않습니다.")

# ==========================================
# 3. GMT ➔ KST 정밀 변환 및 파싱 엔진
# ==========================================
def parse_and_convert_kst(xml_path: str) -> list:
    """
    XML 데이터를 파싱하고 GMT 시간대를 한국 표준시(KST, UTC+9)로 정밀 변환합니다.
    """
    print("[분석] XML 데이터 파싱 및 GMT ➔ KST 시간대 변환을 시작합니다...")
    
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
    except Exception as e:
        print(f"[오류] XML 파싱 실패: {e}")
        return []
        
    events = []
    
    for event in root.findall('event'):
        title = event.find('title').text if event.find('title') is not None else ''
        country = event.find('country').text if event.find('country') is not None else ''
        date_str = event.find('date').text if event.find('date') is not None else ''
        time_str = event.find('time').text if event.find('time') is not None else ''
        impact = event.find('impact').text if event.find('impact') is not None else ''
        forecast = event.find('forecast').text if event.find('forecast') is not None else ''
        previous = event.find('previous').text if event.find('previous') is not None else ''
        
        # 기본값으로 설정
        kst_date = date_str
        kst_time = time_str
        
        # 시간대 변환 대상 여부 판정 (예: 6:00am, 12:30pm과 같은 시각 패턴만 변환)
        if time_str and any(suffix in time_str.lower() for suffix in ['am', 'pm']):
            try:
                # GMT 기준 일시 객체 조립 (XML 포맷: MM-DD-YYYY, e.g., 05-22-2026)
                gmt_dt_str = f"{date_str} {time_str}"
                # 대소문자 무관하게 12시간제 변환
                gmt_dt = datetime.strptime(gmt_dt_str, "%m-%d-%Y %I:%M%p")
                
                # GMT ➔ KST 변환 (+9시간 가산)
                kst_dt = gmt_dt + timedelta(hours=9)
                
                # KST 기준 날짜 및 시간 포맷팅
                kst_date = kst_dt.strftime("%Y-%m-%d")
                kst_time = kst_dt.strftime("%H:%M")
            except Exception as e:
                # 파싱 오류 발생 시 기본 문자열 유지
                pass
        else:
            # All Day, Tentative 등의 특수 문자열 전처리
            if date_str:
                try:
                    # 날짜 형식만이라도 가독성 높은 YYYY-MM-DD로 변환
                    temp_dt = datetime.strptime(date_str, "%m-%d-%Y")
                    kst_date = temp_dt.strftime("%Y-%m-%d")
                except:
                    pass
            if time_str == "All Day":
                kst_time = "하루 종일 (All Day)"
            elif time_str == "Tentative":
                kst_time = "미정 (Tentative)"
            elif not time_str:
                kst_time = "-"

        # 영향력 필터 한글화
        impact_ko = IMPACT_MAPPING.get(impact, impact)
        
        events.append({
            "한국 날짜 (KST)": kst_date,
            "한국 시간 (KST)": kst_time,
            "국가": country,
            "경제지표명": title,
            "중요도/영향력": impact_ko,
            "예측치 (Forecast)": forecast if forecast else "-",
            "이전치 (Previous)": previous if previous else "-"
        })
        
    return events

# ==========================================
# 4. 파일 저장 및 메인 엔트리
# ==========================================
def main():
    print("=" * 60)
    print("  포렉스 팩토리 경제지표 KST 변환 자동화 엔진 가동  ")
    print("=" * 60)
    
    try:
        # 1단계: XML 획득 (로컬 캐시 혹은 다운로드)
        xml_path = fetch_xml_with_cache()
        
        # 2단계: KST 정밀 파싱
        events = parse_and_convert_kst(xml_path)
        if not events:
            print("[오류] 변환할 지표 데이터가 존재하지 않습니다.")
            return

        print(f"[정보] 총 {len(events)}개의 경제지표 일정을 처리했습니다.")
        
        # 3단계: Pandas를 활용한 저장 자동화
        try:
            import pandas as pd
            df = pd.DataFrame(events)
            
            # 고급 엑셀 파일로 저장
            df.to_excel(OUTPUT_EXCEL, index=False)
            print(f"[저장 성공] 엑셀 파일이 저장되었습니다: {os.path.abspath(OUTPUT_EXCEL)}")
            
            # 데이터 미리보기 인쇄
            print("\n" + "=" * 35 + " [상위 5개 지표 미리보기] " + "=" * 35)
            print(df.head(5).to_string(index=False))
            print("=" * 96)
            
        except ImportError:
            print("[경고] pandas 또는 openpyxl 라이브러리가 미설치되어 있습니다.")
            print("[보완] 파이썬 표준 라이브러리 기반의 CSV 파일로 내보내기를 시작합니다.")
            
            import csv
            keys = events[0].keys()
            with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
                dict_writer = csv.DictWriter(f, fieldnames=keys)
                dict_writer.writeheader()
                dict_writer.writerows(events)
            print(f"[저장 성공] CSV 파일이 저장되었습니다: {os.path.abspath(OUTPUT_CSV)}")

    except Exception as e:
        print(f"\n[오류] 경제지표 처리 작업이 중단되었습니다: {e}")

if __name__ == "__main__":
    main()
