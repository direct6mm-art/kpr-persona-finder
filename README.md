# 마케팅 타깃 페르소나 도우미

NVIDIA Nemotron-Personas-Korea 데이터셋(한국인 100만 명 페르소나)을 활용하여
마케팅 캠페인의 타깃 페르소나를 도출하는 **Streamlit 웹앱**입니다.
**외부 API · LLM 불필요** — 순수 데이터 분석만으로 동작합니다.

## 구조

```
marketing-persona-agent/
├── app.py                  # Streamlit 웹앱 메인
├── persona_generator.py    # 데이터 기반 페르소나 생성 로직
├── dataset_tools.py        # 데이터셋 쿼리 함수 3종
├── requirements.txt
└── personas_cache.parquet  # 최초 실행 후 자동 생성 (50K 캐시)
```

## 설치 및 실행

```bash
pip install -r requirements.txt
streamlit run app.py
```

**최초 실행 시** HuggingFace에서 50K 페르소나를 스트리밍하여
`personas_cache.parquet`에 저장합니다 (약 2~3분).
이후 실행은 즉시 로드됩니다.

## 기능

1. **캠페인 브리프 자동 분석** — 텍스트 키워드를 감지해 세그먼트 조건 자동 제안
2. **최대 4개 세그먼트 동시 분석** — 나이·성별·지역·학력·직업·취미 키워드로 필터링
3. **인구통계 통계** — 나이 분포, 성별 비율, 지역·직업·학력 분포
4. **실제 생활상 텍스트** — 데이터셋에서 직접 발췌한 한국인 생활 묘사
5. **규칙 기반 마케팅 전략** — 나이대별 채널·톤앤매너·콘텐츠 형식 자동 추천
6. **마크다운 내보내기** — 분석 결과를 파일로 다운로드

## 데이터셋

- **출처**: [NVIDIA Nemotron-Personas-Korea](https://huggingface.co/datasets/nvidia/Nemotron-Personas-Korea)
- **규모**: 100만 명 한국인 페르소나 (앱은 50K 샘플 사용)
- **필드**: 나이, 성별, 지역, 직업, 학력, 취미, 가족형태, 주거형태, 직업 묘사 텍스트 등
