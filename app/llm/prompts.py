"""Prompt templates for the LLM.

These functions return STRINGS that get fed to the LLM. The quality
of your prompt is the single biggest factor in problem quality —
this is where domain knowledge matters most.
"""
from __future__ import annotations


# JSON schema that the LLM MUST return. Keep this in sync with the
# parsing code in services/problem_gen.py.
PROBLEM_JSON_SCHEMA = """
{
  "title": "string (Korean OK, short)",
  "statement_md": "string (markdown, full problem statement with examples)",
  "tags": ["dp", "graph", "math", ...],
  "difficulty_rating": "integer 800..2800 (Codeforces-style)",
  "time_limit_ms": "integer (typical: 1000, 2000)",
  "memory_limit_mb": "integer (typical: 256)",
  "input_format": "string (one line description per input line)",
  "output_format": "string",
  "testcases": [
    {"input": "raw stdin string\\n", "output": "expected stdout string\\n"}
  ],
  "model_solution": "string (compilable C++17 solution that solves the problem)"
}
""".strip()


from app.categories import ALL_TAGS

ALLOWED_TAGS = sorted(ALL_TAGS)


def build_problem_prompt(
    *,
    target_rating: int,
    weak_tags: list[str],
    recent_titles: list[str],
    target_category: str = "",
) -> str:
    """Build the prompt that asks Gemini to invent a new PS problem.

    ┌─────────────────────────────────────────────────────────────┐
    │  ⚠️  LEARNING-MODE TODO — you write this one!               │
    │                                                             │
    │  This single function decides problem quality more than     │
    │  anything else. Write 5–15 lines.                           │
    │                                                             │
    │  Required:                                                  │
    │    • Mention the target difficulty rating EXPLICITLY        │
    │      (e.g. "Codeforces ~1500 수준")                         │
    │    • Force the LLM to pick tags ONLY from ALLOWED_TAGS      │
    │    • Bias toward `weak_tags` if any are provided            │
    │    • Avoid duplicating `recent_titles`                      │
    │    • Demand JSON matching PROBLEM_JSON_SCHEMA               │
    │    • Demand AT LEAST 3 testcases including 1 edge case      │
    │    • Demand the model_solution actually compiles            │
    │                                                             │
    │  Pro tips:                                                  │
    │    • Include one short example of the desired tone/style    │
    │      (one-shot prompting). This dramatically helps.         │
    │    • Ban LeetCode-style "given an array..." openings if     │
    │      you want a more PS-like flavor.                        │
    │    • Tell the model to first THINK about what techniques    │
    │      a `target_rating` problem requires, then design.       │
    └─────────────────────────────────────────────────────────────┘

    See `PROBLEM_JSON_SCHEMA` and `ALLOWED_TAGS` above.
    """
    # Improved v1 — Korean output, technique-thinking step, BOJ-style format.
    # Feel free to keep iterating (tighten constraints, add one-shot examples).
    cat_hint = (
        f"\n- **이번 문제의 주 카테고리**: {target_category}. 이 카테고리에 해당하는 태그를 반드시 포함할 것."
        if target_category else ""
    )
    weak_hint = (
        f"\n- 다음 태그 중 하나에 비중을 둘 것: {', '.join(weak_tags)}"
        if weak_tags else ""
    )
    avoid = ""
    if recent_titles:
        avoid = "\n- 아래 기존 문제와 주제·구조·핵심 아이디어가 겹치면 절대 안 됨. 완전히 다른 세팅과 알고리즘을 사용할 것:\n"
        for rt in recent_titles[-10:]:
            avoid += f"    * {rt}\n"
    return f"""당신은 Codeforces ~{target_rating} 수준의 문제를 하나 새로 만들어야 합니다.

[작업 순서] 머릿속으로 다음을 순서대로 거친 뒤 JSON만 출력하세요.
  1) {target_rating} 점 수준의 문제는 보통 어떤 관찰/테크닉을 요구하는가?
     (예: 1000~1300 = 단순 그리디·구현, 1400~1700 = 정렬+이분탐색·기본 DP·DSU,
          1800~2100 = 비자명 DP·세그트리·그래프 응용, 2200+ = 고급 자료구조·수학)
  2) 그 테크닉을 자연스럽게 끌어내는 작은 세팅(스토리/제약)을 한 가지 정한다.
  3) 그에 맞는 입력 크기·시간 제한을 정한다.
  4) 모범 답안을 C++17로 먼저 머릿속에 작성한 뒤, 그 정답이 실제로 통과하는
     테스트케이스를 손으로 계산해 만든다.

[필수 규칙]
- 문제 본문(title, statement_md, input_format, output_format)은 **한국어**.
  단, 변수명·코드·태그는 영어 그대로.
- statement_md 는 BOJ/Codeforces 스타일: 도입(상황)→정의→해야 할 일→**제약조건** 순.
- statement_md 안에 반드시 "## 제약조건" 또는 "## 제한" 섹션을 포함하고,
  모든 변수의 범위를 빠짐없이 명시할 것. 예시:
    ## 제약조건
    - 1 ≤ N ≤ 10^5
    - 1 ≤ A_i ≤ 10^9
    - 1 ≤ Q ≤ 10^5
- 태그는 반드시 이 목록 안에서만 선택: {", ".join(ALLOWED_TAGS)}
- 테스트케이스 최소 4개:
    * 작은 예제 1
    * 작은 예제 2 (다른 패턴)
    * 코너 케이스 1 (N=1, 빈 입력, 최솟값/최댓값 등)
    * 큰 입력 1 (제약 상한 근처, 출력은 짧게 유지)
- model_solution 은 컴파일 가능한 C++17, `int main()` 포함, stdin/stdout 사용.
- 입력 마지막에 개행 포함('1 2 3\\n').

[수식 표기 — 최우선 규칙, 반드시 지킬 것!]
- 달러 기호($)를 절대 사용하지 마. $...$ 형태로 감싸는 것 금지.
- 백슬래시 명령어 금지: \\le \\ge \\cdot \\times \\neq \\sum \\frac 등 전부 금지.
- 대신 일반 텍스트와 유니코드 기호만 사용:
    * 부등호: ≤ ≥ < > (유니코드 그대로)
    * 곱하기: × 또는 * (유니코드 또는 별표)
    * 같지 않다: ≠
    * 거듭제곱: 10^9, N^2 (캐럿)
    * 아래첨자: A_i, P_1, B_j (언더스코어)
    * 분수: (a + b) / c (슬래시)
    * 합: sum (그냥 영어)
- 올바른 예: "P_1 - 1 × T = 1 - 1 × 2 = -1"
- 잘못된 예: "$P_1 - 1 \\cdot T = 1 - 1 \\cdot 2 = -1$"

[피할 것]
- "Given an array of N integers..." 같은 LeetCode 클리셰 도입.
- 시간 복잡도가 N^2 으로 충분한데 굳이 N=2*10^5 같은 큰 제약 두기.
- 모범 답안 길이 80줄 초과(검증이 어려워짐).
- 마크다운 코드블록(```) 사용 금지 — statement_md 안에서 예제를 코드블록으로 감싸지 말 것.
{cat_hint}{weak_hint}{avoid}

[출력]
오직 아래 스키마와 일치하는 JSON 한 덩어리. 마크다운 펜스나 설명 텍스트 금지.
{PROBLEM_JSON_SCHEMA}
""".strip()


def system_message_for_problem_gen() -> str:
    """System message used alongside `build_problem_prompt`.

    Kept separate so you can iterate on the *role* the LLM plays
    without rewriting the per-call prompt.
    """
    return (
        "당신은 Codeforces, AtCoder, ICPC 지역대회 출제 경험이 있는 한국인 "
        "PS 출제자입니다. 한국어로 간결하고 모호함 없는 지문을 쓰며, "
        "수학·자료구조를 정확히 다루고, 테스트케이스를 손으로 계산해 "
        "검증한 뒤에만 제출합니다."
    )


def build_hint_prompt(
    statement: str,
    tags: list[str],
    tier: int,
) -> str:
    """Generate a progressive hint for a problem.

    tier 1 = 관찰 (무엇을 주목해야 하는가)
    tier 2 = 접근 (어떤 알고리즘/자료구조를 고려해볼 수 있는가)
    tier 3 = 핵심 아이디어 (구체적 풀이 방향, 단 정답 코드는 절대 포함 금지)
    """
    tier_desc = {
        1: "관찰 단계: 이 문제에서 주목해야 할 성질이나 패턴을 1~2줄로 넌지시 알려줘. 풀이 방법은 절대 언급하지 마.",
        2: "접근 단계: 어떤 종류의 알고리즘/자료구조를 고려해볼 수 있는지 1~2줄로 힌트를 줘. 구체적인 구현은 말하지 마.",
        3: "핵심 아이디어: 풀이의 핵심 논리를 2~3줄로 설명해. 단, 완성된 코드나 의사코드는 절대 포함하지 마.",
    }
    return f"""아래 PS 문제에 대해 **{tier}단계 힌트**를 한국어로 작성하세요.

{tier_desc.get(tier, tier_desc[3])}

[문제]
{statement[:1500]}

[태그 참고]
{", ".join(tags)}

[규칙]
- 정답 코드, 의사코드, 구체적 구현 세부사항 금지.
- LaTeX($...$) 사용 금지. 유니코드(≤, ≥, ×)나 캐럿(10^5) 사용.
- 힌트 텍스트만 출력. 마크다운 펜스나 JSON 금지.
"""


def build_review_prompt(
    statement: str,
    user_code: str,
    verdict: str,
    runtime_ms: int | None,
) -> str:
    """Review user's submitted code after judging."""
    return f"""아래 PS 문제에 대한 사용자의 C++ 제출 코드를 리뷰하세요.

[문제 요약]
{statement[:1000]}

[사용자 코드]
```cpp
{user_code[:3000]}
```

[채점 결과]
verdict: {verdict}, runtime: {runtime_ms}ms

[리뷰 지침]
한국어로 다음 항목을 간결하게 (각 1~3줄):
1. **정확성**: 맞았으면 잘한 점, 틀렸으면 어디서 틀렸을 가능성이 높은지 (정답 코드를 직접 주지는 말 것)
2. **시간복잡도**: 현재 풀이의 복잡도와 더 나은 방법이 있는지
3. **코드 스타일**: 변수명, 관용 패턴(STL 활용 등), 가독성 개선점
4. **한 줄 팁**: 이 유형의 문제에서 기억해둘 만한 테크닉

[규칙]
- LaTeX 금지, 유니코드/캐럿 사용.
- 마크다운 제목(##)과 볼드(**) 사용 OK.
- 코드블록(```)은 짧은 코드 조각에만 사용.
"""


def build_editorial_prompt(
    statement: str,
    tags: list[str],
    model_solution: str,
    difficulty_rating: int,
) -> str:
    """Generate a full editorial after the user solves (or gives up on) a problem."""
    return f"""아래 PS 문제의 **에디토리얼(풀이 해설)**을 한국어로 작성하세요.

[문제]
{statement[:1500]}

[태그]
{", ".join(tags)}

[난이도]
Codeforces ~{difficulty_rating}

[모범 답안]
```cpp
{model_solution[:3000]}
```

[에디토리얼 구성 — 이 순서대로 작성]
1. **핵심 관찰**: 이 문제를 풀기 위해 알아차려야 하는 성질 (1~3줄)
2. **풀이**: 관찰에서 정답까지의 논리 전개 (5~10줄). 왜 이 접근이 맞는지를 설명.
3. **시간복잡도 분석**: O(?) 와 그 이유 (1~2줄)
4. **다른 접근**: 같은 문제를 다르게 풀 수 있는 방법이 있다면 간략히 (2~3줄). 없으면 생략.
5. **변형 문제**: 난이도를 한 단계(200점) 올린 변형 아이디어 1개를 한 줄로 제안.

[규칙]
- LaTeX($...$) 금지. ≤ ≥ × 등 유니코드, 10^5 등 캐럿 표기 사용.
- 마크다운 제목(##), 볼드(**), 코드블록(짧은 조각만) 사용 OK.
- 에디토리얼 텍스트만 출력. JSON 금지.
"""
