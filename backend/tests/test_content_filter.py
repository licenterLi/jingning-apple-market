from app.services.content_filter import find_blocked_terms, is_clean


def test_clean_business_text_passes():
    assert is_clean("仁大镇红富士一级果收购价多少？", "含不含包装和运费，麻烦说清楚。")
    assert is_clean("今年挂果偏少，果径 80 以上的货不多。")


def test_plain_profanity_blocked():
    assert not is_clean("这家的苹果是傻逼才买")
    assert find_blocked_terms("价格乱报，脑残") == ["脑残"]


def test_separator_evasion_blocked():
    assert not is_clean("真 是 傻 逼")
    assert not is_clean("傻-逼一个")
    assert not is_clean("傻\u200b逼")


def test_english_profanity_case_insensitive():
    assert not is_clean("What the FUCK is this price")
