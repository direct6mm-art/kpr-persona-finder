"""
데이터셋 기반 마케팅 페르소나 생성기 (LLM 불필요)
통계 집계 + 텍스트 샘플링 + 규칙 기반 전략으로 페르소나 카드를 생성합니다.
"""
import json
from collections import Counter

from dataset_tools import filter_personas, get_persona_statistics, sample_persona_texts

# ── 나이대별 채널 전략 (규칙 기반) ─────────────────────────────────────

CHANNEL_STRATEGY = {
    (19, 25): {
        "channels": ["TikTok", "인스타그램 릴스", "유튜브 쇼츠"],
        "timing": "밤 10시~자정, 주말 오후",
        "tone": "재미있고 트렌디, 공감 중심, 밈·챌린지 활용",
        "format": "15~30초 숏폼, UGC, 도전과제",
        "influencer": "마이크로 인플루언서, 또래 일반인",
        "keyword": "요즘 대세 / 솔직 후기 / 나만 알기엔 아까운",
    },
    (26, 35): {
        "channels": ["인스타그램", "유튜브", "카카오톡 채널", "네이버 블로그"],
        "timing": "출퇴근(7~9시, 18~20시), 점심(12~13시)",
        "tone": "실용적 정보 + 감성, 스토리와 근거 균형",
        "format": "카드뉴스, 비교 리뷰, 상세 설명",
        "influencer": "라이프스타일·전문가 인플루언서",
        "keyword": "가성비 / 효과 입증 / 내 일상에 딱 맞는",
    },
    (36, 49): {
        "channels": ["카카오톡", "네이버", "유튜브", "인스타그램"],
        "timing": "오전 9~11시, 점심, 저녁 7~9시",
        "tone": "신뢰감 + 구체적 수치, 전문성 강조",
        "format": "상세 정보, 비교 콘텐츠, 전문가 추천",
        "influencer": "전문가, 업계 종사자, 신뢰형 크리에이터",
        "keyword": "검증된 / 후회 없는 선택 / 전문가도 인정",
    },
    (50, 99): {
        "channels": ["카카오톡", "네이버 밴드", "유튜브", "네이버 카페"],
        "timing": "오전 9시~오후 3시",
        "tone": "친근하고 안심시키는, 가족·건강·안전 소구",
        "format": "긴 설명, 스토리텔링, 가족 공감 콘텐츠",
        "influencer": "신뢰도 높은 전문가, 유사 연령대 크리에이터",
        "keyword": "건강 챙기기 / 가족을 위한 선택 / 믿을 수 있는",
    },
}


def _get_strategy(avg_age: float) -> dict:
    for (lo, hi), strat in CHANNEL_STRATEGY.items():
        if lo <= avg_age <= hi:
            return strat
    return CHANNEL_STRATEGY[(36, 49)]


def _top_list_field(personas: list, field: str, n: int) -> list[str]:
    counter: Counter = Counter()
    for p in personas:
        val = p.get(field, [])
        if isinstance(val, str):
            try:
                val = json.loads(val)
            except Exception:
                val = []
        if isinstance(val, list):
            counter.update(str(x) for x in val if x)
    return [item for item, _ in counter.most_common(n)]


def generate_persona(segment_name: str, filter_params: dict) -> dict:
    """
    데이터셋에서 해당 세그먼트의 통계, 텍스트 샘플, 마케팅 전략을 집계하여 반환합니다.
    외부 API 호출 없이 순수 데이터 분석만 사용합니다.
    """
    result = filter_personas(**filter_params, sample_size=30)
    total = result.get("total_matching", 0)
    personas = result.get("personas", [])

    if total == 0:
        from dataset_tools import get_df
        df_size = len(get_df())
        return {"error": f"조건에 맞는 페르소나가 없습니다. 필터를 넓혀보세요.\n\n"
                         f"(로드된 데이터: {df_size:,}개 / 적용된 필터: {filter_params})"}

    stats = get_persona_statistics(filter_params)
    texts = sample_persona_texts(
        filter_params=filter_params,
        fields=[
            "professional_persona",
            "hobbies_and_interests",
            "family_persona",
            "cultural_background",
            "career_goals_and_ambitions",
        ],
        n_samples=5,
    )

    avg_age = stats.get("age", {}).get("mean", 35)

    return {
        "segment_name": segment_name,
        "total_matching": total,
        "stats": stats,
        "top_hobbies": _top_list_field(personas, "hobbies_and_interests_list", 10),
        "top_skills": _top_list_field(personas, "skills_and_expertise_list", 6),
        "text_samples": texts.get("samples", []),
        "strategy": _get_strategy(avg_age),
        "avg_age": avg_age,
    }


# ── 브리프 키워드 → 필터 자동 제안 ────────────────────────────────────

_KEYWORD_MAP: list[tuple[list[str], dict]] = [
    # ── 나이대 (단일) ─────────────────────────────────────────────
    (["10대", "십대", "청소년", "중고생", "고등학생", "중학생", "10대 청소년"],
     {"age_min": 13, "age_max": 19}),
    (["20대", "이십대", "대학생", "청년층", "20대 여성", "20대 남성", "20대 초반", "20대 후반"],
     {"age_min": 20, "age_max": 29}),
    (["30대", "삼십대", "30대 여성", "30대 남성", "30대 직장인", "30대 초반", "30대 후반"],
     {"age_min": 30, "age_max": 39}),
    (["40대", "사십대", "40대 여성", "40대 남성", "중년층", "중년 여성", "중년 남성"],
     {"age_min": 40, "age_max": 49}),
    (["50대", "오십대", "50대 여성", "50대 남성", "장년층", "장년"],
     {"age_min": 50, "age_max": 59}),
    (["60대", "육십대", "60대 이상", "시니어", "어르신", "노인", "실버", "노년층",
      "은퇴", "퇴직", "시니어 세대", "고령", "액티브 시니어"],
     {"age_min": 60, "age_max": 99}),

    # ── 나이대 (복합 범위) ────────────────────────────────────────
    (["MZ", "MZ세대", "밀레니얼", "Z세대", "잘파세대", "젊은 세대", "젊은층", "2030"],
     {"age_min": 20, "age_max": 38}),
    (["2030대", "20~30대", "20-30대", "이삼십대", "20·30대"],
     {"age_min": 20, "age_max": 39}),
    (["3040", "30~40대", "30-40대", "삼사십대", "30·40대", "중장년", "중장년층"],
     {"age_min": 30, "age_max": 49}),
    (["4050", "40~50대", "40-50대", "사오십대", "40·50대"],
     {"age_min": 40, "age_max": 59}),
    (["5060", "50~60대", "50-60대", "오육십대", "50·60대"],
     {"age_min": 50, "age_max": 69}),
    (["X세대", "386세대", "베이비붐", "베이비부머"],
     {"age_min": 45, "age_max": 65}),
    (["신혼", "신혼부부", "예비부부", "결혼 준비", "예비 신랑", "예비 신부"],
     {"age_min": 25, "age_max": 38}),

    # ── 성별 ─────────────────────────────────────────────────────
    (["여성", "여자", "주부", "워킹맘", "엄마", "여성분", "여성들", "여성용",
      "여성을", "여성의", "여성이", "여학생", "여직원", "여성 소비자",
      "여성 타깃", "여성 대상", "여성층", "미시족", "맘", "언니", "누나"],
     {"sex": "여자"}),
    (["남성", "남자", "아빠", "남성분", "남성들", "남성용",
      "남성을", "남성의", "남성이", "남학생", "남직원", "남성 소비자",
      "남성 타깃", "남성 대상", "남성층", "아저씨", "형", "오빠"],
     {"sex": "남자"}),

    # ── 뷰티·패션 ────────────────────────────────────────────────
    (["스킨케어", "뷰티", "화장품", "코스메틱", "메이크업", "K-Beauty", "K뷰티",
      "클렌징", "세럼", "크림", "마스크팩", "선크림", "로션", "에센스",
      "미백", "보습", "안티에이징", "피부 트러블", "피부 관리", "피부"],
     {"sex": "여자", "age_min": 18, "age_max": 50}),
    (["패션", "의류", "옷", "코디", "스타일링", "패션 브랜드", "아웃핏", "의상"],
     {"age_min": 18, "age_max": 45}),
    (["명품", "럭셔리", "하이엔드", "프리미엄 브랜드", "VIP", "고가",
      "명품 브랜드", "럭셔리 브랜드"],
     {"age_min": 28, "age_max": 55,
      "education_levels": ["4년제 대학교", "대학원"]}),
    (["헤어", "미용", "네일", "속눈썹", "피부과", "성형"],
     {"sex": "여자", "age_min": 18, "age_max": 50}),

    # ── 건강·의료 ────────────────────────────────────────────────
    (["헬스", "운동", "피트니스", "다이어트", "요가", "필라테스",
      "홈트", "홈트레이닝", "PT", "퍼스널트레이닝", "체중"],
     {"hobby_keywords": ["헬스", "운동", "피트니스"]}),
    (["건강식품", "영양제", "비타민", "보충제", "건강기능식품", "헬스케어",
      "면역", "건강 관리", "건강 증진", "웰니스", "웰빙"],
     {"age_min": 35, "age_max": 70}),
    (["의료", "병원", "의약", "제약", "치료", "환자", "의약품", "의료기기"],
     {"age_min": 40, "age_max": 80}),

    # ── 음식·식음료 ──────────────────────────────────────────────
    (["음식", "요리", "식품", "맛집", "외식", "레스토랑", "식당", "F&B",
      "푸드", "간식", "디저트", "베이커리", "카페", "커피", "브런치"],
     {"hobby_keywords": ["요리", "맛집", "카페"]}),
    (["배달", "배달앱", "배달 음식", "간편식", "HMR", "밀키트", "가정간편식"],
     {"age_min": 20, "age_max": 45}),
    (["주류", "와인", "맥주", "위스키", "칵테일"],
     {"age_min": 25, "age_max": 50}),

    # ── 육아·가족 ────────────────────────────────────────────────
    (["육아", "임신", "출산", "신생아", "베이비", "아기", "유아", "어린이",
      "초등학생", "아동", "육아용품", "기저귀", "분유"],
     {"sex": "여자", "age_min": 25, "age_max": 42}),
    (["학부모", "엄마들", "주부들", "맘카페", "맘", "육아맘", "워킹맘"],
     {"sex": "여자", "age_min": 28, "age_max": 48}),

    # ── IT·테크 ──────────────────────────────────────────────────
    (["IT", "개발자", "앱", "소프트웨어", "테크", "스타트업", "AI", "인공지능",
      "플랫폼", "SaaS", "B2B", "디지털 전환", "DX", "서비스", "솔루션"],
     {"occupation_keywords": ["개발", "IT", "엔지니어"]}),
    (["스마트폰", "모바일", "가전", "전자제품", "기기", "디바이스", "태블릿", "노트북"],
     {"age_min": 20, "age_max": 50}),

    # ── 여행·레저 ────────────────────────────────────────────────
    (["여행", "관광", "해외여행", "항공", "호텔", "리조트", "캠핑",
      "여행 상품", "투어", "패키지여행", "자유여행", "국내여행"],
     {"hobby_keywords": ["여행", "해외여행", "캠핑"]}),
    (["스포츠", "골프", "테니스", "등산", "낚시", "스키", "서핑", "마라톤"],
     {"hobby_keywords": ["스포츠", "골프", "등산"]}),

    # ── 반려동물 ─────────────────────────────────────────────────
    (["반려동물", "반려견", "반려묘", "펫", "고양이", "강아지",
      "애완동물", "펫푸드", "동물병원", "펫케어"],
     {"hobby_keywords": ["반려동물", "반려견", "반려묘"]}),

    # ── 게임·엔터테인먼트 ─────────────────────────────────────────
    (["게임", "e스포츠", "온라인게임", "모바일게임", "PC게임", "게이머"],
     {"hobby_keywords": ["게임"], "age_min": 15, "age_max": 35}),
    (["콘텐츠", "스트리밍", "OTT", "넷플릭스", "유튜브", "영화", "드라마",
      "웹툰", "웹소설", "엔터테인먼트"],
     {"age_min": 15, "age_max": 45}),

    # ── 금융·부동산 ──────────────────────────────────────────────
    (["금융", "보험", "투자", "재테크", "주식", "ETF", "펀드",
      "자산관리", "절세", "연금", "적금", "대출"],
     {"age_min": 30, "age_max": 60}),
    (["부동산", "아파트", "주택", "청약", "분양", "임대", "전세", "월세", "집"],
     {"age_min": 28, "age_max": 55}),
    (["카드", "신용카드", "체크카드", "페이", "결제", "핀테크", "간편결제"],
     {"age_min": 20, "age_max": 50}),

    # ── 교육 ─────────────────────────────────────────────────────
    (["교육", "학원", "공부", "입시", "수능", "과외", "학습",
      "온라인 교육", "에듀테크", "교육 서비스"],
     {"age_min": 25, "age_max": 50}),
    (["직무교육", "자기계발", "커리어", "이직", "취업", "스펙",
      "자격증", "업스킬링", "리스킬링", "역량"],
     {"age_min": 22, "age_max": 42}),

    # ── 자동차·모빌리티 ───────────────────────────────────────────
    (["자동차", "차량", "전기차", "EV", "드라이브", "SUV", "세단",
      "자동차 브랜드", "모빌리티", "카쉐어링", "렌터카"],
     {"age_min": 28, "age_max": 55}),

    # ── 직업·라이프스타일 ─────────────────────────────────────────
    (["직장인", "회사원", "사무직", "직원", "임직원", "직장 생활",
      "비즈니스맨", "화이트칼라", "샐러리맨"],
     {"occupation_keywords": ["사무", "관리", "영업"]}),
    (["전문직", "의사", "변호사", "회계사", "약사", "교수", "연구원"],
     {"education_levels": ["4년제 대학교", "대학원"],
      "age_min": 28, "age_max": 55}),
    (["자영업", "소상공인", "사업자", "창업", "스몰비즈니스", "사장님"],
     {"occupation_keywords": ["사업", "운영", "대표"]}),
    (["프리랜서", "재택근무", "1인 기업", "긱 워커", "N잡러"],
     {"age_min": 25, "age_max": 45}),

    # ── 가치·라이프스타일 키워드 ──────────────────────────────────
    (["환경", "친환경", "에코", "지속가능", "ESG", "비건", "제로웨이스트"],
     {"age_min": 20, "age_max": 40}),
    (["프리미엄", "고급", "하이엔드", "프리미엄 제품", "고가 제품"],
     {"education_levels": ["4년제 대학교", "대학원"]}),
    (["합리적", "가성비", "알뜰", "저렴", "할인", "혜택", "경제적"],
     {"age_min": 20, "age_max": 50}),
    (["홈리빙", "인테리어", "가구", "소품", "홈데코", "라이프스타일"],
     {"age_min": 25, "age_max": 45}),
    (["독서", "문화", "전시", "공연", "예술", "클래식", "뮤지컬"],
     {"hobby_keywords": ["독서", "문화", "전시"]}),

    # ── 지역 ─────────────────────────────────────────────────────
    (["서울", "수도권", "서울 시내", "서울 거주"],
     {"provinces": ["서울", "경기", "인천"]}),
    (["경기", "경기도", "경기 지역"],
     {"provinces": ["경기"]}),
    (["부산", "경남", "부산 경남"],
     {"provinces": ["부산", "경남"]}),
    (["대구", "경북", "대구 경북"],
     {"provinces": ["대구", "경북"]}),
    (["광주", "전남", "전북", "호남"],
     {"provinces": ["광주", "전남", "전북"]}),
    (["대전", "충청", "충남", "충북"],
     {"provinces": ["대전", "충남", "충북"]}),
    (["제주", "제주도"],
     {"provinces": ["제주"]}),
    (["지방", "비수도권", "전국 각지"],
     {"provinces": ["부산", "대구", "광주", "대전", "울산",
                    "경남", "경북", "전남", "전북", "충남", "충북", "강원", "제주"]}),
]


def suggest_criteria_from_brief(brief: str) -> dict:
    """브리프 텍스트에서 타깃 기준을 자동 추출합니다."""
    suggestions: dict = {}
    for keywords, params in _KEYWORD_MAP:
        if any(kw in brief for kw in keywords):
            for k, v in params.items():
                if k not in suggestions:
                    suggestions[k] = v
                elif k in ("hobby_keywords", "occupation_keywords") and isinstance(v, list):
                    existing = suggestions.get(k, [])
                    suggestions[k] = list(set(existing + v))
                elif k == "education_levels":
                    suggestions[k] = v
                elif k == "provinces" and isinstance(v, list):
                    existing = suggestions.get("provinces", [])
                    suggestions[k] = list(set(existing + v))
    return suggestions


def get_brief_connection(brief: str, result: dict) -> list[str]:
    """브리프와 페르소나 세그먼트의 연결 포인트를 분석해 설명 목록을 반환합니다."""
    if not brief.strip() or "error" in result:
        return []

    sug = suggest_criteria_from_brief(brief)
    if not sug:
        return ["💡 브리프에 나이대·성별·관심사·지역 등의 키워드를 포함하면 연결 분석이 더 정교해집니다."]

    stats = result.get("stats", {})
    avg_age = result.get("avg_age", 35)
    total = result.get("total_matching", 0)
    top_hobbies = result.get("top_hobbies", [])
    insights: list[str] = []

    # 나이 매칭
    if "age_min" in sug or "age_max" in sug:
        brief_min = sug.get("age_min", 0)
        brief_max = sug.get("age_max", 99)
        if brief_min <= avg_age <= brief_max:
            insights.append(
                f"✅ **연령 정확 매칭** — 브리프 타깃 연령({brief_min}~{brief_max}세)과 "
                f"이 세그먼트 평균 연령({avg_age:.0f}세)이 일치합니다."
            )
        else:
            insights.append(
                f"⚠️ **연령 차이** — 브리프 타깃 연령({brief_min}~{brief_max}세)과 "
                f"세그먼트 평균 연령({avg_age:.0f}세)이 다소 차이가 있습니다. 필터 조건 조정을 권장합니다."
            )

    # 성별 매칭
    if "sex" in sug and total > 0:
        sex_dist = stats.get("sex", {})
        target_sex = sug["sex"]
        if target_sex in sex_dist:
            pct = sex_dist[target_sex] / total * 100
            insights.append(
                f"✅ **성별 집중도** — 타깃 성별({target_sex})이 이 세그먼트의 "
                f"**{pct:.0f}%**를 구성해 브리프 타깃과 높은 정합성을 보입니다."
            )

    # 취미/관심사 매칭
    if "hobby_keywords" in sug and top_hobbies:
        brief_kws = sug["hobby_keywords"]
        matched = [h for h in top_hobbies if any(kw in h for kw in brief_kws)]
        if matched:
            insights.append(
                f"✅ **관심사 일치** — 브리프 키워드와 관련된 취미·관심사 "
                f"({', '.join(matched[:3])})가 이 세그먼트에서 두드러집니다."
            )
        else:
            insights.append(
                "💡 **관심사 간접 접근** — 브리프의 관심사 키워드가 세그먼트 주요 취미와 "
                "직접 겹치지 않지만, 라이프스타일 유사성을 기반으로 간접 접근이 가능합니다."
            )

    # 직업 매칭
    if "occupation_keywords" in sug:
        top_occ = stats.get("top_occupations", {})
        brief_occ_kws = sug["occupation_keywords"]
        matched_occ = [occ for occ in top_occ if any(kw in occ for kw in brief_occ_kws)]
        if matched_occ:
            insights.append(
                f"✅ **직업 연관성** — 브리프 타깃 직군과 유사한 직업군 "
                f"({', '.join(matched_occ[:3])})이 이 세그먼트에 집중됩니다."
            )

    # 지역 매칭
    if "provinces" in sug:
        top_prov = stats.get("top_provinces", {})
        matched_prov = [p for p in sug["provinces"] if p in top_prov]
        if matched_prov:
            insights.append(
                f"✅ **지역 집중** — 브리프 타깃 지역({', '.join(sug['provinces'][:3])}) "
                "거주자가 이 세그먼트 상위 지역에 포함됩니다."
            )

    # 교육 수준
    if "education_levels" in sug:
        edu_dist = stats.get("education", {})
        matched_edu = [e for e in sug["education_levels"] if e in edu_dist]
        if matched_edu:
            insights.append(
                f"✅ **학력 프로필 일치** — 브리프가 암시하는 학력 수준 "
                f"({', '.join(matched_edu)})이 이 세그먼트의 주요 분포에 포함됩니다."
            )

    if not insights:
        insights.append(
            "💡 세그먼트가 데이터 기반으로 선정됐습니다. 브리프에 구체적인 키워드를 추가하면 "
            "연결 분석이 더 정교해집니다."
        )

    return insights
