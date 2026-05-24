# ⚔️ Algo Lab — AI 기반 PS 학습 사이트

AI가 사용자의 실력과 약점에 맞춰 경시 프로그래밍(PS) 문제를 자동 생성하고, Docker 샌드박스에서 채점하는 **개인용 학습 도구**입니다.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green)
![Docker](https://img.shields.io/badge/Docker-required-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 주요 기능

| 기능 | 설명 |
|---|---|
| **AI 문제 생성** | Gemini가 한국어 PS 문제를 자동 생성 (BOJ/Codeforces 스타일) |
| **Docker 채점** | AC/WA/TLE/MLE/CE/RE 격리 판정, 시간/메모리 제한 |
| **적응형 난이도** | Elo 레이팅 시스템으로 사용자 수준에 맞는 문제 추천 |
| **8대 카테고리** | 수학·기하학·구현·그리디·문자열·자료구조·그래프·DP + 레이더 차트 |
| **티어 시스템** | Bronze 5 ~ Ruby 1 (solved.ac 스타일, 229개 태그 매핑) |
| **3단계 힌트** | 관찰 → 접근 → 핵심 아이디어 (정답 노출 없이 점진 공개) |
| **AI 코드 리뷰** | 제출 후 정확성·복잡도·스타일·팁 피드백 |
| **SM-2 복습** | 틀린 문제 간격 반복 복습 (Anki식 Spaced Repetition) |
| **커스텀 테스트** | 제출 전 내 입력으로 코드 실행 |
| **대회 일정** | Codeforces·AtCoder·LeetCode 대회 자동 수집 |
| **성장 그래프** | 레이팅 변화 추이 라인 차트 |
| **문제 필터** | 카테고리·상태(AC/WA/미풀이)로 필터링 |

## 스크린샷

```
대시보드: 티어 + 레이더 차트 + 성장 그래프
문제 목록: 필터 + AC/WA 상태 표시 + 티어 뱃지
문제 풀이: 2단 레이아웃 (문제 | Monaco 에디터)
```

## 요구 사항

- **Python** 3.11 이상
- **Docker Desktop** (또는 OrbStack / Colima)
- **Gemini API 키** (무료: https://aistudio.google.com/apikey)

## 설치 (Windows / macOS / Linux)

### 1. 저장소 클론

```bash
git clone https://github.com/YOUR_USERNAME/algorithm-site.git
cd algorithm-site
```

### 2. Python 환경 설정

**uv 사용 (추천):**
```bash
# uv 설치 (아직 없으면)
# macOS/Linux:
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell):
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# 가상환경 + 의존성 설치
uv venv
uv pip install -e .
```

**pip 사용:**
```bash
python -m venv .venv

# macOS/Linux:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

pip install -e .
```

### 3. 환경 변수 설정

```bash
cp .env.example .env
```

`.env` 파일을 열고 다음을 채워주세요:

```env
GEMINI_API_KEY=AIza...     # 필수: Google AI Studio에서 발급
ADMIN_PASSWORD=내비밀번호    # 선택: 비워두면 로그인 없이 사용
SECRET_KEY=아무랜덤문자열     # 선택: 쿠키 서명용
```

### 4. Docker 이미지 빌드

```bash
docker build -t algo-judge:latest -f docker/judge.Dockerfile docker/
```

### 5. 서버 실행

```bash
# uv 사용:
uv run uvicorn app.main:app --reload

# pip 사용:
uvicorn app.main:app --reload
```

브라우저에서 http://localhost:8000 접속.

## Windows 추가 안내

### Docker Desktop 설치
1. https://www.docker.com/products/docker-desktop/ 에서 다운로드
2. 설치 시 **WSL 2 backend** 선택 (권장)
3. 설치 완료 후 Docker Desktop 실행, 트레이 아이콘이 안정될 때까지 대기
4. 터미널에서 `docker --version` 확인

### PowerShell에서 실행
```powershell
# .env 파일 복사
copy .env.example .env
# 에디터로 열기
notepad .env

# Docker 이미지 빌드
docker build -t algo-judge:latest -f docker/judge.Dockerfile docker/

# 서버 실행
uv run uvicorn app.main:app --reload
```

### 자주 발생하는 문제
| 증상 | 해결 |
|---|---|
| `docker: command not found` | Docker Desktop 실행 후 터미널 재시작 |
| `uv: command not found` | PowerShell에서 `irm https://astral.sh/uv/install.ps1 \| iex` |
| `LLM_MODEL_LIGHT not set` | `.env` 파일에 모델명 확인 |
| 채점이 안 됨 | `docker build -t algo-judge:latest -f docker/judge.Dockerfile docker/` 재실행 |
| 한글 깨짐 | 터미널 인코딩을 UTF-8로 설정 (`chcp 65001`) |

## 기술 스택

| 영역 | 기술 |
|---|---|
| Backend | FastAPI (Python) |
| Frontend | Jinja2 + HTMX + Tailwind CSS (CDN) |
| Editor | Monaco Editor (CDN) |
| Database | SQLite + SQLModel |
| LLM | Gemini 2.5 Flash via LiteLLM |
| Judge | Docker (gcc:13 이미지) |
| Charts | Chart.js |

## 프로젝트 구조

```
algorithm-site/
├── app/
│   ├── main.py              # FastAPI 진입점 + 라우트
│   ├── auth.py              # 로그인 시스템
│   ├── db.py                # SQLite 연결
│   ├── models.py            # 데이터 모델
│   ├── tier.py              # 티어 시스템 (B5~R1)
│   ├── categories.py        # 8대 카테고리 + 229 태그
│   ├── templates_env.py     # Jinja2 설정 + 마크다운 필터
│   ├── routes/
│   │   ├── problems.py      # 문제 CRUD + 필터
│   │   ├── submissions.py   # 제출 + 커스텀 테스트
│   │   ├── hints.py         # 힌트 + 코드 리뷰
│   │   └── reviews.py       # 복습 큐
│   ├── services/
│   │   ├── problem_gen.py   # AI 문제 생성
│   │   ├── grading.py       # 채점 흐름
│   │   ├── rating.py        # Elo 레이팅
│   │   ├── weakness.py      # 약점 탐지
│   │   ├── recommender.py   # 문제 추천
│   │   ├── srs.py           # SM-2 간격 반복
│   │   ├── hint.py          # 힌트/리뷰 생성
│   │   ├── editorial.py     # 에디토리얼 생성
│   │   └── contests.py      # 대회 일정 수집
│   ├── llm/
│   │   ├── client.py        # LLM 추상화 (LiteLLM)
│   │   └── prompts.py       # 프롬프트 템플릿
│   ├── judge/
│   │   └── sandbox.py       # Docker 호출
│   └── templates/           # Jinja2 HTML
├── docker/
│   ├── judge.Dockerfile     # 채점 이미지
│   ├── judge.sh             # 컴파일 스크립트
│   └── runner.py            # 테스트케이스 실행기
├── data/                    # SQLite DB (gitignore)
├── .env.example
└── pyproject.toml
```

## 라이선스

MIT License
