# 📋 반도체 및 채권금리 뉴스 요약 에이전트 & 경제지표 자동 파서 개발명세서

본 명세서는 실시간 금융 뉴스 및 글로벌 경제지표 일정을 수집·분석하고 한국 시간(KST)으로 자동 전처리하여 리포트와 엑셀로 출력하는 **금융 자동화 솔루션**의 아키텍처 및 설계 명세서입니다.

---

## 1. 프로젝트 개요 (Overview)
* **프로젝트명**: 보고서 자동화 베이직 솔루션 (Report Automation Basic Solution)
* **원격 저장소**: [Report-automation-Basic-](https://github.com/KOJH-archive/Report-automation-Basic-.git)
* **설계 철학**:
  - **무제한 기동성 (Zero Dependency)**: 표준 라이브러리 기반으로 외부 라이브러리 의존성 최소화.
  - **지능형 성능 가속 (Local Caching)**: 불필요한 네트워크 호출을 차단하여 WAF(방화벽) 및 Rate Limit(429) 원천 우회.
  - **무설치 환경 오케스트레이션**: `uv`를 적용하여 수동 라이브러리 설치 없이 실행 환경 자동 수동 배포.

---

## 2. 파일 구조 및 구성 (File Directory)

```
report-forge 및 datasheet-generator/
│
├── .gitignore                   # 자동 생성되는 임시 캐시 및 산출물 파일 자동 제외
│
├── semiconductor_bond_agent.py  # 반도체 & 채권 실시간 뉴스 분석 에이전트 (로컬 LLM 연동)
├── run_news_summary_kor_eng.bat # 에이전트 실행 및 윈도우 UTF-8 스트림 고정 배치 파일
│
├── forex_factory_calendar.py    # 포렉스 팩토리 경제지표 파서 & KST 자동 변환 엔진
└── run_forex_calendar.bat       # uv run을 적용한 캘린더 자동 수집 배치 파일 (무설치 엑셀 빌드)
```

---

## 3. 세부 기능 및 아키텍처 (Detailed Architecture)

### 📊 [Component 1] 반도체 & 채권 실시간 뉴스 요약 에이전트
* **목적**: 지난 1주일간 발생한 반도체 산업 및 국채금리 거시경제의 핵심 뉴스 수집 및 정밀 금융 요약 생성.
* **설계 특징**:
  - **추론형 모델 방어**: `google/gemma-4-e4b`와 같은 로컬 추론형 모델의 대규모 백그라운드 추론 토큰 소진에 대비해 `max_tokens`를 **`3000`**으로 대폭 상향하여 잘림(Truncation) 현상 완벽 방어.
  - **정량적 Fact 프롬프트**: 애널리스트 수준의 구체적 지표(%, bp, 달러) 및 거시 일정의 직접 인용을 강제하여 뻔하고 피상적인 내용 배제.
  - **자동 로깅**: 분석이 완료되면 콘솔 출력과 동시에 [news_summary_report.md](file:///c:/Users/jongh/Downloads/report-forge%20%EB%B0%8F%20datasheet-generator/news_summary_report.md)에 자동 누적 저장.

### 📅 [Component 2] 포렉스 팩토리 경제지표 자동 수집 및 KST 변환기
* **목적**: 금주 발표될 글로벌 거시 경제지표 일정을 한국 시간(KST)으로 변환하고 엑셀 표(`.xlsx`)로 즉각 출력.
* **설계 특징**:
  - **Cloudflare WAF 우회**: 차단 방화벽이 없는 전용 미디어 서버(`nfs.faireconomy.media`)를 타겟팅하여 연결.
  - **12시간 지능형 로컬 캐시 (Cache)**: 포렉스 팩토리의 엄격한 시간당 호출 한계(Rate Limit - HTTP 429) 블록을 완벽 회피하기 위해, 12시간 동안은 다운로드된 `forex_factory_calendar.xml` 캐시 파일을 재사용하여 1초 이내 초고속 실행 보장.
  - **GMT ➔ KST 정밀 변환 엔진**: XML 피드가 제공하는 GMT(UTC+0) 날짜 및 시각 데이터를 정밀 파싱하고 **정확히 9시간을 가산**하여 한국 표준시(KST)로 자동 변환(날짜 변경선 완벽 처리). `All Day`나 `Tentative` 같은 특수 일정 문자열도 예외 없이 안전 필터링.
  - **의존성 자동 다운로드 (`uv run`)**: 사용자가 파이썬 패키지를 수동으로 설치하지 않도록, `run_forex_calendar.bat` 내부에서 `uv run --with pandas --with openpyxl` 명령어를 적용해 고수준 엑셀 쓰기 자동화.

---

## 4. 인코딩 및 가독성 최적화 명세 (UX Design)
* **다중 레이어 인코딩**: 윈도우 기본 CMD 인코딩(`CP949`)과 Python 표준 입출력 스트림(`UTF-8`) 간의 충돌로 인한 크래시를 막기 위해 `sys.stdout.reconfigure(encoding='utf-8')` 엔진 및 `set PYTHONIOENCODING=utf-8` 환경변수를 이중 도입.
* **이모지 중요도 시각화**: 중요 지표를 즉각 판별할 수 있도록 영향력(Impact) 정보를 한글화 및 시각 매핑 처리:
  - `High` ➔ **`높음 (🔴)`**
  - `Medium` ➔ **`보통 (🟡)`**
  - `Low` ➔ **`낮음 (🟢)`**
  - `Holiday` ➔ **`휴일 (⚪)`**

---

## 5. 실행 가이드 (Execution Manual)

### 1) 뉴스 요약 에이전트 기동
1. LM Studio 로컬 서버(포트 `1234`)를 켜고 LLM 모델을 로드합니다.
2. [run_news_summary_kor_eng.bat](file:///c:/Users/jongh/Downloads/report-forge%20%EB%B0%8F%20datasheet-generator/run_news_summary_kor_eng.bat)을 더블 클릭해 실행합니다.

### 2) 경제지표 수집 및 엑셀 출력 기동
1. [run_forex_calendar.bat](file:///c:/Users/jongh/Downloads/report-forge%20%EB%B0%8F%20datasheet-generator/run_forex_calendar.bat)을 더블 클릭해 실행합니다.
2. 실행이 완료되면 동일 폴더 내에 생성된 **[forex_factory_calendar.xlsx](file:///c:/Users/jongh/Downloads/report-forge%20%EB%B0%8F%20datasheet-generator/forex_factory_calendar.xlsx)** 파일을 열어 지표 일정을 즉시 확인합니다.
