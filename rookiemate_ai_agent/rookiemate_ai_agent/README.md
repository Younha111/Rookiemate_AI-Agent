
# RookieMate AI Agent

## 주제
개인의 일상과 성장을 돕는 AI Agent  
신입사원의 업무 적응과 성장을 돕는 AI Agent

## 한 줄 소개
RookieMate는 신입사원이 하루 동안 경험한 교육, 회의, 업무 내용을 입력하면 핵심 요약, 개념 설명, 복습 질문, 멘토 질문 리스트, 다음날 Action Item, 주간 성장 리포트를 자동 생성하는 개인 성장형 AI Agent입니다.

## 문제 정의
신입사원은 입사 초기에 많은 교육 자료, 회의 내용, 현장 용어를 접하지만 이를 체계적으로 정리하고 성장으로 연결하기 어렵습니다.  
특히 반도체 제조/공정 업무는 공정 용어, 장비 parameter, defect, reliability, 품질 보고 방식 등 익숙해져야 할 내용이 많습니다.

## 주요 기능
1. 일일 업무/학습 기록 분석
2. 핵심 키워드 추출
3. 반도체/업무 용어 설명
4. 복습 질문 자동 생성
5. 멘토에게 물어볼 질문 생성
6. 다음날 Action Item 제안
7. 주간 성장 리포트 생성
8. 기록 JSON 저장 및 다운로드

## 실행 방법

```bash
pip install streamlit pandas
streamlit run app.py
```

## 사용 예시 입력

오늘 W plug 공정 교육을 들었다. TiN barrier와 Ti adhesion layer가 나왔는데 둘의 역할이 헷갈렸다.
CMP에서는 dishing과 erosion defect를 배웠고, pattern density가 defect에 영향을 준다고 들었다.
멘토님이 문제 발생 시 5Why로 root cause를 찾는 습관이 중요하다고 했다.

## 제출/발표용 설명
본 Agent는 신입사원의 일상적인 업무 기록을 성장 데이터로 전환합니다.  
단순 메모를 핵심 요약, 개념 학습, 복습 질문, 멘토링 질문, 실행 계획으로 바꾸어 신입사원이 빠르게 업무에 적응하고 지속적으로 성장할 수 있도록 돕습니다.

## 확장 아이디어
- LLM API 연결을 통한 자연어 분석 고도화
- 회사 교육자료 PDF 업로드 후 RAG 기반 질의응답
- Outlook/Google Calendar 연동
- 멘토링 기록 자동 정리
- 개인 역량별 성장 그래프 제공
