# 📋 반도체 및 채권금리 뉴스 요약 에이전트 AI 개발명세서 (Development Specification)

본 명세서는 실시간 금융 뉴스 데이터 수집 및 로컬 추론형 LLM(LM Studio)을 결합하여 고밀도 정량 분석 보고서를 자동 생성하는 **반도체 및 채권금리 뉴스 요약 에이전트 AI**의 설계 및 아키텍처 명세서입니다.

---

## 1. 프로젝트 개요 (Overview)
* **프로젝트명**: 반도체 및 채권금리 뉴스 요약 에이전트 AI (Semiconductor & Bond Yield Summary Agent AI)
* **목적**: 지난 1주일간 발생한 반도체 산업 및 국채금리 거시경제의 핵심 정량 데이터(수치, 기업 동향)를 실시간 수집하고 로컬 LLM을 통해 정밀 요약 및 향후 의제/전망을 자동으로 파일화하여 기록.
* **설계 철학**: 
  - **의존성 제로 (Keep it Raw)**: 표준 라이브러리만을 활용하여 파이썬 환경이 있는 어떤 시스템이든 의존 라이브러리 설치 없이 즉시 실행 가능.
  - **지능형 방어 설계 (Defensive Design)**: 로컬 인프라(서버 오프라인, 추론형 모델 토큰 고갈, 한글 인코딩 불일치)로 발생할 수 있는 잠재 오류를 원천 차단.

---

## 2. 시스템 아키텍처 및 데이터 흐름 (Architecture & Data Flow)

### ■ 데이터 파이프라인 흐름도
```mermaid
graph TD
    A[Google News RSS Feed] -->|실시간 XML 수집| B[Python Agent: fetch_google_news]
    B -->|데이터 정제 & 제목 추출| C[Python Agent: Context Assembly]
    D[LM Studio Local Server] -->|활성화 모델 자동 감지| E[Python Agent: get_lm_studio_model]
    C & E -->|고밀도 정량 분석 프롬프트 결합| F[Python Agent: API Request POST]
    F -->|max_tokens: 3000 & 추론 처리| G[LM Studio: google/gemma-4-e4b]
    G -->|정밀 리포트 반환| H[Python Agent: Output Router]
    H -->|표준 출력 UTF-8 강제| I[Windows CMD Console]
    H -->|파일 로깅 UTF-8| J[news_summary_report.md]
```

---

## 3. 파일 구조 및 구성 (File Structure)

### 1) [semiconductor_bond_agent.py](file:///c:/Users/jongh/Downloads/report-forge%20%EB%B0%8F%20datasheet-generator/semiconductor_bond_agent.py) (핵심 로직 파일)
* **역할**: 뉴스 수집, LLM 서버 통신, 마크다운 파일 자동 기록, 표준 출력 제어 및 예외 가이드 출력.
* **구현 핵심 API**:
  - `fetch_google_news(keyword, max_results)`: 구글 뉴스 검색 RSS API 호출 및 파싱.
  - `check_lm_studio_server(base_url)`: 로컬 서버 구동 상태 점검.
  - `get_lm_studio_model(base_url)`: 활성화된 LLM 모델 자동 탐색.
  - `generate_summary(semi_news, bond_news, base_url)`: 고밀도 애널리스트 프롬프트 인젝션 및 POST 호출.

### 2) [run_agent.bat](file:///c:/Users/jongh/Downloads/report-forge%20%EB%B0%8F%20datasheet-generator/run_agent.bat) (원클릭 배치 파일)
* **역할**: 윈도우 셸 상에서 환경 변수를 조율하고 에이전트를 정상 구동하며, 터미널 닫힘을 일시 정지(`pause`) 제어.
* **구현 내용**:
  - `cd /d "%~dp0"`: 공백이 포함된 폴더 경로를 절대 경로로 안전하게 인식 및 이동.
  - `set PYTHONIOENCODING=utf-8`: 파이썬 런타임 표준 입출력을 UTF-8로 고정하여 특수 문자 인코딩 에러 원천 방지.

### 3) [news_summary_report.md](file:///c:/Users/jongh/Downloads/report-forge%20%EB%B0%8F%20datasheet-generator/news_summary_report.md) (자동 저장 파일)
* **역할**: 가장 최신의 분석 보고서(시간 정보, 적용 모델 정보 포함)를 누적 기록 및 덮어쓰기 형태로 영구 보존.

---

## 4. 기술 명세 및 설계적 특징 (Technical Details)

### 1) 추론형 로컬 모델(Reasoning Model) 방어 설계
* **이슈**: `google/gemma-4-e4b`와 같은 최신 로컬 추론 모델은 내부 추론 단계(`reasoning_content`)에서 대규모의 토큰을 보이지 않게 먼저 소모하여 `max_tokens: 1000` 예산이 조기 소진됨으로써 최종 출력 도중 문장이 끊기는 결함이 존재함.
* **해결책**: 페이로드 내의 `max_tokens` 값을 **`3000`**으로 상향하여, 로컬 모델이 추론을 마치고도 리포트 전체를 완벽하게 인쇄할 수 있도록 충분한 버퍼를 제공함.

### 2) 인코딩 통합 해결 패턴 (Multi-layer Encoding Safety)
* **이슈**: 윈도우 기본 CMD(`EUC-KR/CP949`) 환경에서 UTF-8 기반 마크다운 이모지(📊, ✍️) 및 한글 한자(`및` 등) 해석 오류 및 `UnicodeEncodeError` 크래시 발생.
* **해결책**:
  - **배치 레벨**: `PYTHONIOENCODING=utf-8` 환경변수를 설정하여 파이썬 표준 런타임 스트림 강제 동기화.
  - **파이썬 레벨**: `sys.stdout.reconfigure(encoding='utf-8')` 구문을 엔트리 포인트 최상단에 구현하여 배치 파일 없이 독자적으로 스크립트만 실행할 때도 동일한 인코딩 호환성을 보장.

### 3) 2단계 체인-오브-스토트(CoT) 프롬프트 엔지니어링
* **이슈**: 2줄 요약으로만 즉시 이동할 경우 LLM 압축 과정에서 미세 공정 규격, 국채 변동 bp 등 정량 데이터가 모두 유실되고 피상적인 개념만 남게 됨.
* **해결책**:
  - **1단계 (정량 팩트 명시화)**: 반도체 및 국채 금리에서 수집한 기사 헤드라인을 바탕으로 구체적인 팩트와 수치 데이터 Top 3를 정량 추출하도록 유도.
  - **2단계 (고밀도 압축)**: 명시화된 정량 팩트를 종합하여 금융사 애널리스트 톤앤매너로 핵심 요약 1줄, 향후 리스크/기회 1줄(한영 각각)로 완성하도록 통제.

---

## 5. 실행 및 문제 해결 가이드 (Execution & Troubleshooting)

### ■ 정상 구동 조건
1. **LM Studio 구동**: 포트 `1234`로 로컬 서버 실행 (`Started` 상태 유지).
2. **모델 로드**: 최소 1개 이상의 일반 언어 생성 LLM(예: `google/gemma-4-e4b`)이 메모리에 탑재(Load)되어 있어야 함.

### ■ 예외 발생 대응 시나리오
* **LM Studio 연결 불가능 시**:
  - 스크립트가 로컬 서버 포트 연결을 주기적으로 검사하여 오프라인으로 확인되면, 크래시 없이 **LM Studio 실행 및 포트 바인딩 단계별 가이드라인**을 출력하도록 설계됨.
* **뉴스 데이터 네트워크 지연 시**:
  - 구글 RSS 파싱 실패 시, 예외 캐처가 작동하여 사용자에게 네트워크 통신 상태를 다시 점검할 수 있도록 예외 안내를 콘솔에 기록함.
