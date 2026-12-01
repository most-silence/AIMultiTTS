from __future__ import annotations

import re
from dataclasses import dataclass

_DIALOGUE_VERBS = r"说道|问道|答道|喊道|叫道|笑道|低声道|喃喃道|道"
_NAME = r"[\u4e00-\u9fa5A-Za-z·]{1,8}"
_SPEAKER_RE = re.compile(rf"({_NAME})(?:{_DIALOGUE_VERBS})[：:，, ]?")
_QUOTE_RE = re.compile(r"[“「『\"](.+?)[”」』\"]", re.DOTALL)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?；;…])")


@dataclass
class UtteranceDraft:
    text: str
    kind: str
    speaker_hint: str | None = None


def _extract_speaker(prefix: str) -> str | None:
    matches = _SPEAKER_RE.findall(prefix)
    return matches[-1] if matches else None


def segment(text: str) -> list[UtteranceDraft]:
    """把中文文本切成旁白/对白语句。"""
    drafts: list[UtteranceDraft] = []
    for raw in _SENTENCE_SPLIT_RE.split(text):
        sentence = raw.strip()
        if not sentence:
            continue

        quotes = list(_QUOTE_RE.finditer(sentence))
        if quotes:
            cursor = 0
            for match in quotes:
                prefix = sentence[cursor : match.start()].strip()
                if prefix:
                    drafts.append(UtteranceDraft(prefix, "narration"))
                hint = _extract_speaker(prefix) or _extract_speaker(sentence[: match.start()])
                content = match.group(1).strip()
                if content:
                    drafts.append(UtteranceDraft(content, "dialogue", hint))
                cursor = match.end()
            tail = sentence[cursor:].strip()
            if tail:
                drafts.append(UtteranceDraft(tail, "narration"))
            continue

        speaker_match = _SPEAKER_RE.search(sentence)
        if speaker_match and len(sentence) - speaker_match.end() >= 2:
            drafts.append(
                UtteranceDraft(
                    sentence,
                    "dialogue",
                    speaker_match.group(1),
                )
            )
        else:
            drafts.append(UtteranceDraft(sentence, "narration"))

    return drafts


def chunk(drafts: list[UtteranceDraft], max_chars: int = 160) -> list[UtteranceDraft]:
    """把相邻同类语句合并到目标长度以内，避免单块过长。"""
    result: list[UtteranceDraft] = []
    for draft in drafts:
        if (
            result
            and result[-1].kind == draft.kind
            and result[-1].speaker_hint == draft.speaker_hint
            and len(result[-1].text) + len(draft.text) <= max_chars
        ):
            result[-1].text += draft.text
        else:
            result.append(UtteranceDraft(draft.text, draft.kind, draft.speaker_hint))
    return result
