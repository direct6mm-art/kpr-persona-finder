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
        return {"error": "조건에 맞는 페르소나가 없습니다. 필터를 넓혀보세요."}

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
    # 나이대
    (["10대"], {"age_min": 13, "age_max": 19}),
    (["20대", "이십대", "대학생"], {"age_min": 20, "age_max": 29}),
    (["30대", "삼십대"], {"age_min": 30, "age_max": 39}),
    (["40대", "사십대"], {"age_min": 40, "age_max": 49}),
    (["50대", "오십대"], {"age_min": 50, "age_max": 59}),
    (["60대", "시니어", "어르신", "노인", "실버"], {"age_min": 60, "age_max": 99}),
    (["MZ", "MZ세대", "젊은 세대"], {"age_min": 20, "age_max": 38}),
    # 성별
    (["여성", "여자", "주부", "워킹맘", "엄마", "여성분"], {"sex": "여자"}),
    (["남성", "남자", "아빠"], {"sex": "남자"}),
    # 뷰티/패션
    (["스킨케어", "뷰티", "화장품", "코스메틱", "메이크업", "K-Beauty"],
     {"sex": "여자", "age_min": 18, "age_max": 45}),
    (["패션", "명품", "럭셔리", "프리미엄 패션"],
     {"age_min": 25, "age_max": 45,
      "education_levels": ["4년제 대학교", "대학원"]}),
    # 건강/운동
    (["헬스", "운동", "피트니스", "다이어트"],
     {"hobby_keywords": ["헬스", "운동", "피트니스", "다이어트"]}),
    (["건강식품", "영양제", "건강관리"], {"age_min": 40, "age_max": 70}),
    # 육아
    (["육아", "임신", "아이", "어린이", "유아"],
     {"sex": "여자", "age_min": 25, "age_max": 42}),
    # IT/테크
    (["IT", "개발자", "앱", "소프트웨어", "테크", "스타트업"],
     {"occupation_keywords": ["개발", "IT", "엔지니어", "소프트웨어"]}),
    # 여행
    (["여행", "관광", "해외여행", "항공"],
     {"hobby_keywords": ["여행", "해외여행", "캠핑"]}),
    # 음식
    (["음식", "요리", "식당", "외식", "맛집", "F&B"],
     {"hobby_keywords": ["요리", "맛집", "외식"]}),
    # 반려동물
    (["반려동물", "반려견", "반려묘", "펫"],
     {"hobby_keywords": ["반려동물", "반려견", "반려묘"]}),
    # 게임
    (["게임", "e스포츠", "온라인게임"],
     {"hobby_keywords": ["게임"], "age_min": 15, "age_max": 35}),
    # 고학력/전문직
    (["프리미엄", "고급", "하이엔드", "전문직", "고학력", "화이트칼라"],
     {"education_levels": ["4년제 대학교", "대학원"]}),
    # 지역
    (["서울", "수도권"], {"provinces": ["서울", "경기", "인천"]}),
    (["부산", "경남"], {"provinces": ["부산", "경남"]}),
    (["지방", "비수도권"], {"provinces": ["부산", "대구", "광주", "대전", "울산", "경남", "경북", "전남", "전북", "충남", "충북", "강원", "제주"]}),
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
