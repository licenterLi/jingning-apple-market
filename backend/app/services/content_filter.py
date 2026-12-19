"""讨论区内容用语拦截。

规则集中在 BANNED_TERMS，命中即拒绝发布（不做部分打码，避免读者仍看到脏词）。
匹配前会去掉空白、标点和零宽字符，并把英文转小写，避免“傻 逼”“傻-逼”“FUCK”这类拆字绕过。
"""
from __future__ import annotations

import re

# 仅收录明确的辱骂/人身攻击用语；不要把“垃圾果”“差评”等正常业务评价放进来。
BANNED_TERMS: tuple[str, ...] = (
    "傻逼", "傻b", "傻比", "沙比", "煞笔", "傻卵", "二逼", "装逼",
    "脑残", "智障", "弱智", "白痴", "废物", "贱人", "婊子", "畜生",
    "王八蛋", "混账", "杂种", "狗东西", "狗日的", "草泥马", "操你", "我操", "卧槽",
    "去死", "死全家", "全家死", "滚蛋", "滚粗",
    "fuck", "shit", "bitch", "asshole", "bastard",
)

_SEPARATORS = re.compile(r"[\s\u200b\u200c\u200d\ufeff\W_]+", re.UNICODE)


def _normalize(text: str) -> str:
    return _SEPARATORS.sub("", text or "").lower()


_NORMALIZED_TERMS = tuple((term, _normalize(term)) for term in BANNED_TERMS)


def find_blocked_terms(*texts: str | None) -> list[str]:
    """返回命中的词；只用于服务端日志与判断，不把命中词回显给用户。"""
    normalized = _normalize("\n".join(t for t in texts if t))
    return [term for term, norm in _NORMALIZED_TERMS if norm and norm in normalized]


def is_clean(*texts: str | None) -> bool:
    return not find_blocked_terms(*texts)
