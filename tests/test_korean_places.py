"""Korean place names for the weather tool (no network)."""

from __future__ import annotations

import pytest

from ultron.server import korean_places as kp


@pytest.mark.parametrize(
    ("text", "place"),
    [
        ("서울 날씨 어때?", "서울"),
        ("오늘 서울 날씨 어때?", "서울"),
        ("부산은 내일 비 와?", "부산"),
        ("전라남도 구례군 날씨 알려줘", "전라남도 구례군"),
        ("제주도 이번 주 날씨는?", "제주도"),
        ("날씨 어때?", ""),
        ("내일 우산 챙겨야 해?", ""),
    ],
)
def test_weather_place(text: str, place: str) -> None:
    assert kp.weather_place(text) == place


@pytest.mark.parametrize("text", ["CPU 온도 알려줘", "방이 너무 더워", "계산기 열어 줘", "What's the weather in Seoul?"])
def test_not_a_korean_weather_question(text: str) -> None:
    assert kp.weather_place(text) is None


@pytest.mark.parametrize(
    ("name", "first"),
    [
        ("서울", ("Seoul", "en")),
        ("서울특별시 강남구", ("Seoul", "en")),
        ("강동구", ("Seoul", "en")),
        ("여의도", ("Seoul", "en")),
        ("부산광역시", ("Busan", "en")),
        ("해운대", ("Busan", "en")),
        ("제주도", ("Jeju", "en")),
        ("경기도", ("Suwon", "en")),
        ("남양주시", ("Namyangju", "en")),
        ("전라남도 구례군", ("구례", "ko")),
    ],
)
def test_candidates(name: str, first: tuple[str, str]) -> None:
    assert kp.candidates(name)[0] == first


def test_unknown_county_falls_back_to_its_province() -> None:
    assert kp.candidates("전라남도 구례군") == [("구례", "ko"), ("Muan", "en")]


def test_english_names_are_left_to_the_geocoder() -> None:
    assert kp.candidates("Seoul") == []
