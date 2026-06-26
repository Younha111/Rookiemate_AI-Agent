
import os
import json
import re
from datetime import datetime, date
from pathlib import Path
from collections import Counter, defaultdict

import streamlit as st
import pandas as pd

DATA_PATH = Path("rookiemate_logs.json")

# -----------------------------
# Basic knowledge base
# -----------------------------
GLOSSARY = {
    "CMP": "Chemical Mechanical Planarization. 웨이퍼 표면을 화학 반응과 기계적 연마로 평탄화하는 공정입니다. Dishing, erosion, scratch, particle defect 등이 주요 관리 포인트입니다.",
    "DISHING": "CMP 중 금속 배선 영역이 주변 절연막보다 더 깊게 파이는 결함입니다. 금속 영역이 넓거나 pattern density가 낮을 때 심해질 수 있습니다.",
    "EROSION": "CMP 중 조밀한 패턴 영역에서 절연막과 금속이 함께 과도하게 제거되어 전체 표면이 낮아지는 현상입니다.",
    "ALD": "Atomic Layer Deposition. 전구체와 반응물을 순차적으로 주입해 원자층 수준으로 박막을 증착하는 공정입니다. Self-limiting 반응, conformality, GPC가 핵심입니다.",
    "PEALD": "Plasma Enhanced ALD. 플라즈마를 이용해 반응성을 높인 ALD입니다. 저온 증착에 유리하지만 plasma damage와 ion energy 관리가 중요합니다.",
    "W PLUG": "Contact/via를 채우기 위해 사용하는 텅스텐 플러그입니다. 일반적으로 Ti/TiN liner/barrier 위에 W를 증착합니다.",
    "TIN": "Titanium Nitride. W plug나 metal stack에서 diffusion barrier, adhesion layer, contact stack 구성요소로 쓰입니다.",
    "EM": "Electromigration. 전류에 의해 금속 원자가 이동하여 void/hillock이 생기고 배선 신뢰성이 저하되는 현상입니다.",
    "MTTF": "Mean Time To Failure. 신뢰성 시험에서 평균 고장 시간을 뜻합니다. EM 평가에서는 Black's equation과 함께 자주 사용됩니다.",
    "TDDB": "Time Dependent Dielectric Breakdown. 절연막에 전계를 인가했을 때 시간에 따라 절연 파괴가 발생하는 신뢰성 지표입니다.",
    "YIELD": "수율. 전체 칩 또는 다이 중 정상 동작하는 비율입니다. 공정 결함, 장비 안정성, 설계 마진 등이 영향을 줍니다.",
    "DEFECT": "공정 중 발생하는 particle, scratch, void, bridge, open, residue 등 비정상 요소입니다.",
    "5WHY": "문제의 근본 원인을 찾기 위해 '왜?'를 반복하는 원인 분석 방법입니다.",
    "8D": "8 Disciplines. 품질 문제 해결을 위한 체계적 보고/분석 방법론입니다.",
    "RCA": "Root Cause Analysis. 문제의 직접 원인이 아니라 근본 원인을 찾는 분석 과정입니다.",
    "FDC": "Fault Detection and Classification. 장비/공정 데이터를 이용해 이상 상태를 탐지하고 분류하는 방법입니다.",
    "SPC": "Statistical Process Control. 공정 데이터를 통계적으로 관리하여 이상 변동을 감지하는 방법입니다.",
}

KEYWORD_CATEGORIES = {
    "공정 지식": ["CMP", "ALD", "PEALD", "CVD", "PVD", "ETCH", "LITHO", "W PLUG", "TIN", "DIFFUSION", "BARRIER", "CONTACT", "VIA", "RDL"],
    "신뢰성/품질": ["EM", "MTTF", "TDDB", "YIELD", "DEFECT", "FAILURE", "RELIABILITY", "VOID", "HILLOCK", "OPEN", "SHORT"],
    "장비/데이터": ["FDC", "SPC", "SENSOR", "RECIPE", "CHAMBER", "PRESSURE", "TEMPERATURE", "PLASMA", "TREND", "MONITORING"],
    "문제 해결": ["5WHY", "8D", "RCA", "ROOT CAUSE", "TROUBLESHOOTING", "ANALYSIS", "COUNTERMEASURE"],
    "커뮤니케이션": ["MENTOR", "MEETING", "REPORT", "PRESENTATION", "QUESTION", "FEEDBACK", "회의", "멘토", "보고", "질문"],
}

STOPWORDS = set("""
오늘 어제 내일 그리고 그래서 하지만 그런데 또한 관련 대해 대한 있는 없는 했다 배웠다 들었다 아직 조금 많이
the and for with from this that into about after before during process issue problem
""".split())

def load_logs():
    if DATA_PATH.exists():
        try:
            return json.loads(DATA_PATH.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []

def save_logs(logs):
    DATA_PATH.write_text(json.dumps(logs, ensure_ascii=False, indent=2), encoding="utf-8")

def normalize_text(text):
    return re.sub(r"\s+", " ", text.strip())

def extract_keywords(text, top_n=12):
    upper = text.upper()
    hits = []
    for term in GLOSSARY:
        if term in upper:
            hits.append(term)
    tokens = re.findall(r"[A-Za-z0-9가-힣\-\+\/]{2,}", text)
    tokens = [t for t in tokens if t.lower() not in STOPWORDS and len(t) >= 2]
    freq = Counter(tokens)
    common = [w for w, _ in freq.most_common(top_n)]
    merged = []
    for x in hits + common:
        if x not in merged:
            merged.append(x)
    return merged[:top_n]

def classify_categories(text):
    upper = text.upper()
    scores = {}
    for cat, keys in KEYWORD_CATEGORIES.items():
        score = sum(1 for k in keys if k in upper)
        if score:
            scores[cat] = score
    if not scores:
        scores["일반 업무/학습"] = 1
    return scores

def split_sentences(text):
    parts = re.split(r"(?<=[.!?。！？])\s+|[。\n]+", text)
    parts = [p.strip(" -•\t") for p in parts if len(p.strip()) > 3]
    return parts

def make_summary(text):
    sents = split_sentences(text)
    if not sents:
        return ["입력된 기록이 짧아 핵심 내용을 충분히 추출하기 어렵습니다."]
    # Prefer sentences containing known terms or uncertainty markers
    priority = []
    for s in sents:
        u = s.upper()
        score = 0
        score += sum(2 for term in GLOSSARY if term in u)
        score += sum(1 for marker in ["헷갈", "어렵", "중요", "문제", "원인", "개선", "배웠", "들었"] if marker in s)
        priority.append((score, s))
    priority.sort(key=lambda x: x[0], reverse=True)
    picked = [s for _, s in priority[:4]]
    return picked

def explain_terms(keywords):
    explanations = []
    for k in keywords:
        ku = k.upper()
        if ku in GLOSSARY:
            explanations.append((ku, GLOSSARY[ku]))
    return explanations[:6]

def make_review_questions(keywords, categories):
    qs = []
    if any(k in ["CMP", "DISHING", "EROSION"] for k in keywords):
        qs.append("CMP에서 dishing과 erosion은 각각 어떤 조건에서 심해지는가?")
    if any(k in ["W PLUG", "TIN", "BARRIER", "CONTACT"] for k in keywords):
        qs.append("W plug stack에서 Ti/TiN/W 각각의 역할은 무엇인가?")
    if any(k in ["EM", "MTTF"] for k in keywords):
        qs.append("Electromigration과 MTTF는 원인과 지표 관점에서 어떻게 다른가?")
    if "문제 해결" in categories:
        qs.append("오늘 다룬 문제를 5Why 방식으로 분석하면 1차 원인과 근본 원인은 무엇인가?")
    if "장비/데이터" in categories:
        qs.append("장비 데이터에서 정상 변동과 이상 신호를 구분하기 위해 어떤 parameter를 봐야 하는가?")
    if not qs:
        qs = [
            "오늘 배운 내용 중 실제 업무에 바로 적용할 수 있는 개념은 무엇인가?",
            "아직 명확하지 않은 용어 또는 메커니즘은 무엇인가?",
            "내일 같은 상황이 반복된다면 어떤 행동을 먼저 할 것인가?",
        ]
    while len(qs) < 3:
        qs.append("오늘 기록한 내용 중 멘토에게 확인하면 좋은 질문은 무엇인가?")
    return qs[:5]

def make_mentor_questions(keywords, text):
    qs = []
    if any(k in ["CMP", "DISHING", "EROSION"] for k in keywords):
        qs.append("CMP defect가 발생했을 때 현장에서 가장 먼저 확인하는 공정 parameter는 무엇인가요?")
    if any(k in ["W PLUG", "TIN", "BARRIER", "CONTACT"] for k in keywords):
        qs.append("W plug에서 Ti와 TiN의 역할을 adhesion/contact/barrier 관점으로 구분하면 어떻게 설명할 수 있나요?")
    if any(k in ["SPC", "FDC", "RECIPE", "CHAMBER"] for k in keywords):
        qs.append("장비 이상을 판단할 때 SPC/FDC data 중 어떤 항목을 우선순위로 확인하나요?")
    if any(k in ["EM", "MTTF", "TDDB"] for k in keywords):
        qs.append("신뢰성 지표를 실제 양산 품질 의사결정에 반영할 때 가장 중요한 기준은 무엇인가요?")
    qs.append("제가 오늘 이해한 내용 중 현업 관점에서 틀리거나 부족한 부분이 있을까요?")
    return qs[:5]

def make_action_items(keywords, categories):
    items = []
    if "공정 지식" in categories:
        items.append("오늘 나온 공정 flow를 layer stack 기준으로 다시 그려보기")
    if "신뢰성/품질" in categories:
        items.append("고장 메커니즘과 측정 지표를 원인-결과 관계로 정리하기")
    if "장비/데이터" in categories:
        items.append("관련 parameter를 정상 범위, 이상 징후, 대응 action으로 나누어 표로 정리하기")
    if "문제 해결" in categories:
        items.append("오늘 이슈를 5Why 또는 RCA 템플릿으로 재작성하기")
    items.append("멘토에게 확인할 질문 1개를 내일 오전에 먼저 물어보기")
    return items[:5]

def generate_report(text):
    text = normalize_text(text)
    keywords = extract_keywords(text)
    categories = classify_categories(text)
    summary = make_summary(text)
    terms = explain_terms(keywords)
    review_qs = make_review_questions(keywords, categories)
    mentor_qs = make_mentor_questions(keywords, text)
    actions = make_action_items(keywords, categories)

    return {
        "date": str(date.today()),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "raw_text": text,
        "keywords": keywords,
        "categories": categories,
        "summary": summary,
        "terms": terms,
        "review_questions": review_qs,
        "mentor_questions": mentor_qs,
        "action_items": actions,
    }

def weekly_report(logs):
    if not logs:
        return None
    all_keywords = []
    cat_counter = Counter()
    question_counter = Counter()
    for log in logs:
        all_keywords.extend(log.get("keywords", []))
        cat_counter.update(log.get("categories", {}))
        question_counter.update(log.get("review_questions", []))
    top_keywords = Counter(all_keywords).most_common(10)
    return {
        "top_keywords": top_keywords,
        "category_scores": cat_counter,
        "frequent_questions": question_counter.most_common(5),
    }

# -----------------------------
# UI
# -----------------------------
st.set_page_config(page_title="RookieMate AI Agent", page_icon="🧠", layout="wide")

st.title("🧠 RookieMate")
st.caption("신입사원의 업무 적응과 성장을 돕는 AI Agent")

with st.sidebar:
    st.header("메뉴")
    page = st.radio("이동", ["일일 기록 분석", "주간 성장 리포트", "기록 관리", "Agent 소개"])
    st.divider()
    st.markdown("**권장 사용법**")
    st.markdown("1. 하루 업무/교육 내용을 자유롭게 입력\n2. 핵심 요약과 보완 개념 확인\n3. 멘토 질문과 내일 action item 실행\n4. 주간 리포트로 성장 추적")

logs = load_logs()

if page == "일일 기록 분석":
    st.subheader("오늘의 업무/학습 기록 입력")

    example = """오늘 W plug 공정 교육을 들었다. TiN barrier와 Ti adhesion layer가 나왔는데 둘의 역할이 헷갈렸다.
CMP에서는 dishing과 erosion defect를 배웠고, pattern density가 defect에 영향을 준다고 들었다.
멘토님이 문제 발생 시 5Why로 root cause를 찾는 습관이 중요하다고 했다."""

    user_text = st.text_area("오늘 배운 내용, 회의 메모, 헷갈린 개념을 적어주세요.", value=example, height=220)

    if st.button("분석하기", type="primary"):
        if len(user_text.strip()) < 5:
            st.warning("분석할 내용을 조금 더 입력해주세요.")
        else:
            report = generate_report(user_text)

            st.success("분석 완료")

            c1, c2 = st.columns([1, 1])
            with c1:
                st.markdown("### 1. 오늘의 핵심 요약")
                for item in report["summary"]:
                    st.write(f"- {item}")

                st.markdown("### 2. 추출 키워드")
                st.write(", ".join(report["keywords"]))

                st.markdown("### 3. 성장 카테고리")
                cat_df = pd.DataFrame(
                    [{"카테고리": k, "점수": v} for k, v in report["categories"].items()]
                )
                st.dataframe(cat_df, use_container_width=True, hide_index=True)

            with c2:
                st.markdown("### 4. 개념 설명")
                if report["terms"]:
                    for term, desc in report["terms"]:
                        st.markdown(f"**{term}**: {desc}")
                else:
                    st.info("등록된 반도체 용어가 적게 감지되었습니다. 그래도 아래 복습 질문을 활용할 수 있습니다.")

                st.markdown("### 5. 복습 질문")
                for q in report["review_questions"]:
                    st.write(f"- {q}")

            st.markdown("### 6. 멘토에게 물어볼 질문")
            for q in report["mentor_questions"]:
                st.write(f"- {q}")

            st.markdown("### 7. 내일 Action Item")
            for a in report["action_items"]:
                st.write(f"- {a}")

            if st.button("이 분석 결과 저장하기"):
                logs.append(report)
                save_logs(logs)
                st.success("저장되었습니다. 왼쪽 메뉴의 '주간 성장 리포트'에서 누적 결과를 볼 수 있습니다.")

elif page == "주간 성장 리포트":
    st.subheader("주간 성장 리포트")
    if not logs:
        st.info("아직 저장된 기록이 없습니다. 먼저 일일 기록을 분석하고 저장해주세요.")
    else:
        wr = weekly_report(logs)
        st.markdown(f"저장된 기록 수: **{len(logs)}개**")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("### 많이 등장한 키워드")
            kw_df = pd.DataFrame(wr["top_keywords"], columns=["키워드", "횟수"])
            st.dataframe(kw_df, use_container_width=True, hide_index=True)

        with col2:
            st.markdown("### 성장 영역 분포")
            cat_df = pd.DataFrame(
                [{"카테고리": k, "누적 점수": v} for k, v in wr["category_scores"].items()]
            )
            st.bar_chart(cat_df.set_index("카테고리"))

        st.markdown("### 반복적으로 점검할 질문")
        for q, count in wr["frequent_questions"]:
            st.write(f"- {q}  `{count}회`")

        st.markdown("### 다음 주 추천 목표")
        top_cats = [k for k, _ in wr["category_scores"].most_common(3)]
        if "공정 지식" in top_cats:
            st.write("- 주요 공정 flow를 단순 암기보다 layer/function 관점으로 설명할 수 있게 정리하기")
        if "신뢰성/품질" in top_cats:
            st.write("- defect, failure mode, reliability metric을 원인-결과 구조로 연결하기")
        if "장비/데이터" in top_cats:
            st.write("- recipe parameter와 sensor trend를 연결해 이상 징후를 해석하는 연습하기")
        if "문제 해결" in top_cats:
            st.write("- 5Why/RCA 템플릿으로 실제 이슈 1개를 분석해보기")
        st.write("- 멘토 질문 리스트를 매주 3개 이상 누적하고 답변을 별도 정리하기")

elif page == "기록 관리":
    st.subheader("저장된 기록 관리")
    if not logs:
        st.info("저장된 기록이 없습니다.")
    else:
        for i, log in enumerate(reversed(logs), 1):
            with st.expander(f"{i}. {log.get('created_at', '')} / {', '.join(log.get('keywords', [])[:5])}"):
                st.markdown("**원문 기록**")
                st.write(log.get("raw_text", ""))
                st.markdown("**Action Items**")
                for a in log.get("action_items", []):
                    st.write(f"- {a}")

        st.download_button(
            "기록 JSON 다운로드",
            data=json.dumps(logs, ensure_ascii=False, indent=2),
            file_name="rookiemate_logs.json",
            mime="application/json",
        )

        if st.button("모든 기록 삭제"):
            save_logs([])
            st.success("모든 기록이 삭제되었습니다. 새로고침하면 반영됩니다.")

elif page == "Agent 소개":
    st.subheader("Agent 기획 의도")
    st.markdown("""
### 문제 정의
신입사원은 입사 초기에 교육, 회의, 현장 용어, 멘토링 내용을 짧은 시간 안에 흡수해야 합니다.
하지만 하루하루 배운 내용이 흩어지기 쉽고, 무엇을 복습해야 하는지 또는 어떤 질문을 해야 하는지 놓치기 쉽습니다.

### 해결 방향
RookieMate는 일일 업무/학습 기록을 분석해 다음 결과를 제공합니다.

- 핵심 요약
- 반도체/업무 용어 설명
- 복습 질문
- 멘토 질문 리스트
- 다음날 Action Item
- 주간 성장 리포트

### 기대 효과
- 신입사원의 온보딩 속도 향상
- 모르는 개념의 조기 발견
- 멘토링 효율 개선
- 개인 성장 이력의 누적 관리
- 업무 회고 습관 형성
""")
