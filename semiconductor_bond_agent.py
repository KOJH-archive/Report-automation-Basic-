import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime

# ==========================================
# 1. 뉴스 데이터 수집 기능 (구글 뉴스 RSS 피드 파싱)
# ==========================================
def fetch_google_news(keyword: str, max_results: int = 10) -> list:
    """
    주어진 키워드로 최근 1주일간의 구글 뉴스를 검색하고 RSS 피드를 파싱하여 제목과 일자를 반환합니다.
    """
    # 지난 7일간의 뉴스를 가져오기 위해 'when:7d' 쿼리 사용
    query = urllib.parse.quote(f"{keyword} when:7d")
    url = f"https://news.google.com/rss/search?q={query}&hl=ko&gl=KR&ceid=KR:ko"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    req = urllib.request.Request(url, headers=headers)
    
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            xml_data = response.read()
            root = ET.fromstring(xml_data)
            
            news_list = []
            for item in root.findall(".//item")[:max_results]:
                title = item.find("title").text if item.find("title") is not None else ""
                pub_date_str = item.find("pubDate").text if item.find("pubDate") is not None else ""
                
                # 뉴스 매체명 분리 (보통 "뉴스 제목 - 매체명" 형태로 오기 때문에 처리)
                if " - " in title:
                    title_clean = " - ".join(title.split(" - ")[:-1])
                    media = title.split(" - ")[-1]
                else:
                    title_clean = title
                    media = "알 수 없음"
                
                news_list.append({
                    "title": title_clean.strip(),
                    "media": media.strip(),
                    "date": pub_date_str
                })
            return news_list
    except Exception as e:
        print(f"[{keyword}] 뉴스 가져오기 중 오류 발생: {e}")
        return []

# ==========================================
# 2. LM Studio 로컬 LLM 정보 수집 기능
# ==========================================
def check_lm_studio_server(base_url: str = "http://127.0.0.1:1234") -> bool:
    """
    LM Studio 서버가 켜져 있는지 연결 테스트를 수행합니다.
    """
    url = f"{base_url}/v1/models"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=2) as response:
            return response.status == 200
    except Exception:
        return False

def get_lm_studio_model(base_url: str = "http://127.0.0.1:1234") -> str:
    """
    LM Studio 서버에 현재 로드되어 있는 첫 번째 언어 모델(LLM)을 자동으로 확인합니다.
    """
    url = f"{base_url}/v1/models"
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            data = json.loads(response.read().decode("utf-8"))
            models = data.get("data", [])
            
            if models:
                # 임베딩 모델(embedding)이 아닌 일반 LLM 모델 우선 검색
                for model in models:
                    model_id = model.get("id", "")
                    if "embed" not in model_id.lower():
                        return model_id
                # 일반 LLM이 없다면 첫 번째 모델 반환
                return models[0].get("id")
    except Exception:
        pass
    
    return "unknown"

# ==========================================
# 3. 뉴스 요약 및 전망 생성 기능 (로컬 LLM 연동)
# ==========================================
def generate_summary(semi_news: list, bond_news: list, base_url: str = "http://127.0.0.1:1234") -> str:
    """
    수집된 반도체와 채권 뉴스 목록을 분석하여 한글 2줄, 영문 2줄 요약을 로컬 LLM을 통해 생성합니다.
    """
    if not check_lm_studio_server(base_url):
        return """[경고] LM Studio 서버(http://127.0.0.1:1234)가 현재 실행 중이 아닙니다!

에이전트가 로컬에서 뉴스를 요약하고 분석하기 위해서는 LM Studio가 실행되어 있어야 합니다.
다음 지침에 따라 서버를 시작해 주세요:

1. LM Studio 프로그램을 실행합니다.
2. 로컬 LLM 모델(예: google/gemma-4-e4b 또는 qwen 모델 등)을 로드합니다.
3. LM Studio 좌측 메뉴의 'Developer Console' 또는 'Local Server' 아이콘을 클릭합니다.
4. [Start Server] 버튼을 눌러 로컬 서버(포트 1234)를 활성화합니다.
5. 서버가 'Started' 상태가 되면 이 프로그램을 다시 실행해 주세요."""

    model_id = get_lm_studio_model(base_url)
    print(f"[정보] LM Studio 연결 성공! 활성화된 모델: {model_id}")
    
    # 프롬프트 데이터 구성
    semi_news_str = "\n".join([f"- {n['title']} ({n['media']}, {n['date']})" for n in semi_news])
    bond_news_str = "\n".join([f"- {n['title']} ({n['media']}, {n['date']})" for n in bond_news])
    
    # 글로벌 투자은행(IB) 애널리스트 수준의 구체적이고 정량적인 분석 프롬프트
    prompt = f"""당신은 글로벌 투자 은행의 수석 매크로 및 테크 산업 분석가입니다.
아래 제공된 지난 1주일간의 '반도체' 및 '국채금리' 관련 주요 뉴스들을 깊이 있게 분석하여, 전문 투자자가 참고할 수 있는 정량적이고 구체적인 리포트를 작성해 주세요.

[제공된 뉴스 헤드라인]
■ 반도체 관련 뉴스:
{semi_news_str}

■ 채권금리 관련 뉴스:
{bond_news_str}

[작성 가이드라인 - 엄격 준수]
1. 겉핡기식의 뻔하고 추상적인 표현(예: "글로벌 불확실성 가중", "반도체 장기 성장 잠재력", "금리 고공행진", "지정학적 리스크")은 절대로 사용하지 마십시오.
2. 뉴스로부터 구체적인 사실 관계(기업명: TSMC, 엔비디아, 삼성전자, SK하이닉스, 연준 등), 수치(%, bp, 달러 가격 등), 구체적인 일정 및 정책 발표 내용을 추출하여 문맥에 녹여 내십시오.
3. 아래 출력 포맷을 정확히 유지하되, 모든 기술 및 서술은 전문적인 금융/산업 분석 보고서 톤앤매너를 유지하십시오.
4. 인사말, 인트로, 아웃트로는 일절 작성하지 마십시오.

[출력 포맷]
### 📊 분야별 핵심 팩트 & 수치 요약
■ 반도체 동향 Fact Top 3:
- (1) <구체적 수치, 기업명, AI 칩 수요나 DRAM 고정거래가 등 전문적 사실 1줄 서술>
- (2) <글로벌 반도체 기업 실적 가이던스나 미세 공정 로드맵 등의 구체적 사실 1줄 서술>
- (3) <주요 공급망 및 규제 정책 변동에 따른 구체적 사실 1줄 서술>

■ 채권금리 동향 Fact Top 3:
- (1) <미국 또는 한국 국채금리의 구체적 변동치(bp, %) 및 국채 입찰 결과 1줄 서술>
- (2) <연준/한국은행 통화 정책, 물가지표(CPI, PCE) 수치 변동 등 거시 경제 사실 1줄 서술>
- (3) <금리 변동이 기술주/반도체 기업 자본비용 및 주가 밸류에이션에 미친 구체적 변동 사실 1줄 서술>

### ✍️ 핵심 종합 분석 (2줄 요약)
[한글 요약]
1. 지난주 핵심 뉴스 요약: <추상적인 서술을 배제하고, 핵심 기업 실적 수치나 금리 변동 폭(bp/%) 등을 엮어 한 주간의 매크로-반도체 흐름을 1줄로 조밀하게 요약>
2. 향후 주요 의제 및 전망: <앞으로 발표될 핵심 거시지표 일정이나 기업 가이던스 등을 구체적으로 인용하여 향후 리스크와 기회를 1줄로 전문적 서술>

[English Summary]
1. Weekly News Summary: <A high-density, professional 1-line summary integrating specific business figures and rate fluctuations in English>
2. Key Agendas & Outlook: <A professional 1-line outlook in English referencing upcoming macroeconomic data schedules or corporate indicators>
"""

    payload = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": "당신은 지시사항을 완벽하게 따르는 분석 에이전트 AI입니다. 지정된 포맷만을 정교하게 출력하며, 어떠한 설명이나 인트로도 덧붙이지 않습니다."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.3,
        "max_tokens": 3000
    }
    
    req_url = f"{base_url}/v1/chat/completions"
    headers = {"Content-Type": "application/json"}
    
    try:
        data_json = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(req_url, data=data_json, headers=headers, method="POST")
        
        with urllib.request.urlopen(req, timeout=180) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            answer = res_data["choices"][0]["message"]["content"]
            return answer.strip()
    except Exception as e:
        return f"로컬 LLM API 호출 중 오류가 발생했습니다: {e}"

# ==========================================
# 4. 에이전트 실행 진입점 (단위 테스트 마인드셋)
# ==========================================
if __name__ == "__main__":
    import sys
    try:
        # 윈도우 cmd 등에서 이모지 출력 시 발생하는 인코딩(CP949) 오류 방지
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

    print("=" * 60)
    print("  반도체 및 채권금리 실시간 뉴스 요약 에이전트 실행 시작  ")
    print("=" * 60)
    
    # 1단계: 실시간 뉴스 수집
    print("[1/3] 구글 뉴스 RSS로부터 최근 1주일 반도체 뉴스 수집 중...")
    semi_news = fetch_google_news("반도체", max_results=8)
    print(f"      -> {len(semi_news)}개의 최근 반도체 뉴스를 수집했습니다.")
    
    print("[2/3] 구글 뉴스 RSS로부터 최근 1주일 채권금리 뉴스 수집 중...")
    bond_news = fetch_google_news("채권금리", max_results=8)
    print(f"      -> {len(bond_news)}개의 최근 채권금리 뉴스를 수집했습니다.")
    
    if not semi_news and not bond_news:
        print("[오류] 뉴스 데이터를 수집하지 못했습니다. 네트워크 상태를 확인해 주세요.")
        exit(1)
        
    # 2단계: 로컬 LLM을 통한 분석 요약 생성
    print("[3/3] 로컬 LM Studio 서버와 통신하여 분석 요약을 작성하고 있습니다...")
    result = generate_summary(semi_news, bond_news)
    
    # 3단계: 결과 출력
    print("\n" + "=" * 60)
    print("                     [분석 에이전트 결과]                    ")
    print("=" * 60)
    print(result)
    print("=" * 60)

    # 4단계: 최신 분석 결과를 파일로 자동 저장 (Premium UX)
    try:
        import os
        script_dir = os.path.dirname(os.path.abspath(__file__))
        report_path = os.path.join(script_dir, "news_summary_report.md")
        
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        report_content = f"""# 📊 반도체 및 채권금리 실시간 뉴스 요약 리포트

> 📅 **생성 시각**: {current_time}
> 🤖 **분석 모델**: {get_lm_studio_model()}

---

## 📝 AI 분석 요약 결과

{result}

---
*본 리포트는 실시간 구글 뉴스 RSS와 로컬 LLM(LM Studio)을 연동하여 매번 실행 시마다 새롭게 자동 생성됩니다.*
"""
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_content)
        print(f"\n[저장 완료] 최신 분석 보고서가 저장되었습니다: \n            -> {report_path}\n")
    except Exception as e:
        print(f"\n[오류] 보고서 파일 저장 실패: {e}")
