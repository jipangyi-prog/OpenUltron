"""Korean place names -> names the weather service's geocoder finds.

Open-Meteo's geocoder misses most Hangul names ("서울", "제주") and picks villages
of the same name for others ("부산" -> a hamlet in 충청북도). Its English names
inside Korea work, so the weather tool looks Hangul names up here first.
ponytail: a fixed table of provinces, cities and big-city districts; a district
or 군 not listed falls back to the geocoder (tests/test_korean_places.py).
"""

from __future__ import annotations

import re

# Hangul name -> English name the geocoder resolves inside Korea (countryCode=KR).
# A province gives its capital or main city; a district gives its city.
_PLACES: dict[str, str] = {
    # Provinces and metropolitan cities
    "서울": "Seoul",
    "부산": "Busan",
    "대구": "Daegu",
    "인천": "Incheon",
    "광주": "Gwangju",
    "대전": "Daejeon",
    "울산": "Ulsan",
    "세종": "Sejong",
    "경기": "Suwon",
    "강원": "Chuncheon",
    "충북": "Cheongju",
    "충청북": "Cheongju",
    "충남": "Hongseong",
    "충청남": "Hongseong",
    "전북": "Jeonju",
    "전라북": "Jeonju",
    "전남": "Muan",
    "전라남": "Muan",
    "경북": "Andong",
    "경상북": "Andong",
    "경남": "Changwon",
    "경상남": "Changwon",
    "제주": "Jeju",
    # Cities
    "수원": "Suwon",
    "성남": "Seongnam",
    "고양": "Goyang",
    "용인": "Yongin-si",
    "부천": "Bucheon",
    "안산": "Ansan",
    "안양": "Anyang",
    "남양주": "Namyangju",
    "화성": "Hwaseong",
    "평택": "Pyeongtaek",
    "의정부": "Uijeongbu",
    "시흥": "Siheung",
    "파주": "Paju",
    "김포": "Gimpo",
    "광명": "Gwangmyeong",
    "하남": "Hanam",
    "이천": "Icheon",
    "오산": "Osan",
    "구리": "Guri",
    "군포": "Gunpo",
    "양주": "Yangju",
    "춘천": "Chuncheon",
    "원주": "Wonju",
    "강릉": "Gangneung",
    "속초": "Sokcho",
    "동해": "Donghae",
    "삼척": "Samcheok",
    "청주": "Cheongju",
    "충주": "Chungju",
    "천안": "Cheonan",
    "아산": "Asan",
    "공주": "Gongju",
    "보령": "Boryeong",
    "서산": "Seosan",
    "논산": "Nonsan",
    "당진": "Tangjin",
    "홍성": "Hongseong",
    "전주": "Jeonju",
    "군산": "Gunsan",
    "익산": "Iksan",
    "정읍": "Jeongeup",
    "남원": "Namwon",
    "목포": "Mokpo",
    "여수": "Yeosu",
    "순천": "Suncheon",
    "나주": "Naju",
    "광양": "Gwangyang",
    "무안": "Muan",
    "포항": "Pohang",
    "경주": "Gyeongju",
    "구미": "Gumi",
    "김천": "Gimcheon",
    "안동": "Andong",
    "영주": "Yeongju",
    "경산": "Gyeongsan",
    "창원": "Changwon",
    "마산": "Changwon",
    "김해": "Gimhae",
    "진주": "Jinju",
    "양산": "Yangsan",
    "거제": "Geoje",
    "통영": "Tongyeong",
    "밀양": "Miryang",
    "서귀포": "Seogwipo",
}
# Big-city districts (구) and neighbourhoods: the city's weather.
for _gu in (
    "강남 강동 강북 강서 관악 광진 구로 금천 노원 도봉 동대문 동작 마포 서대문 서초 "
    "성동 성북 송파 양천 영등포 용산 은평 종로 중랑 여의도 잠실 홍대 명동 신촌 이태원"
).split():
    _PLACES.setdefault(_gu, "Seoul")
for _gu in "해운대 수영 동래 사하 사상 기장 서면 광안리 남포".split():
    _PLACES.setdefault(_gu, "Busan")

_SUFFIX = re.compile(r"(특별자치시|특별자치도|특별시|광역시|자치시|자치도|시|군|구|도|동|읍|면)$")
HANGUL = re.compile(r"[가-힣]")


_PARTICLE = re.compile(r"(에서|으로|은|는|이|가|의|에)$")
# "온도"/"더워" are left out: "CPU 온도", "방이 더워" aren't about the weather outside.
_WEATHER = re.compile(r"날씨|기온|일기\s*예보|기상|미세\s*먼지|우산|[비눈]\s*(?:와|오|올|내리|안\s*와)")
_WHEN = re.compile(r"오늘|내일|모레|지금|현재|이번|주|이번주|주말|오전|오후|아침|점심|저녁|밤|요즘|좀|혹시|그럼|거기")


def _known(word: str) -> str | None:
    # as written first: "강동" and "여의도" end in what looks like a suffix
    return _PLACES.get(word) or _PLACES.get(_SUFFIX.sub("", word))


def weather_place(text: str) -> str | None:
    """For a Korean weather question, the place words before "날씨" etc. ("" = none named).

    None when it isn't a Korean weather question. "전라남도 구례군 날씨 어때?" ->
    "전라남도 구례군"; "부산은 내일 비 와?" -> "부산"; "날씨 어때?" -> "".
    """
    m = _WEATHER.search(text)
    if not m or not HANGUL.search(text):
        return None
    words = [re.sub(r"[^\w]", "", w) for w in text[: m.start()].split()]
    words = [w if _known(w) else (_PARTICLE.sub("", w) or w) for w in words if HANGUL.search(w)]
    return " ".join(w for w in words if not _WHEN.fullmatch(w))


def candidates(name: str) -> list[tuple[str, str]]:
    """Geocoder queries to try in order, as (name, language), most specific place first.

    "서울특별시 강남구" -> [("Seoul", "en")]; "전라남도 구례군" -> [("구례", "ko"),
    ("Muan", "en")]: a 군 the table lacks goes to the geocoder in Korean (only a
    populated hit counts there), then the province's main city.
    """
    out: list[tuple[str, str]] = []
    for word in reversed([w for w in re.split(r"[\s,]+", name.strip()) if HANGUL.search(w)]):
        word = word if _known(word) else (_PARTICLE.sub("", word) or word)
        english = _known(word)
        query = (english, "en") if english else (_SUFFIX.sub("", word) or word, "ko")
        if query not in out:
            out.append(query)
    return out
