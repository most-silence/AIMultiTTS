from aimultitts.services.segmenter import chunk, segment


def test_quoted_dialogue_extracts_speaker() -> None:
    drafts = segment("林黛玉道：“你来了。”她笑了。")
    assert any(d.kind == "dialogue" and d.speaker_hint == "林黛玉" for d in drafts)
    assert any(d.kind == "narration" for d in drafts)


def test_plain_sentence_is_narration() -> None:
    drafts = segment("今天天气很好。")
    assert len(drafts) == 1
    assert drafts[0].kind == "narration"
    assert drafts[0].speaker_hint is None


def test_chunk_merges_same_kind() -> None:
    drafts = segment("第一句。第二句。第三句。")
    merged = chunk(drafts, max_chars=160)
    assert len(merged) == 1
    assert merged[0].text == "第一句。第二句。第三句。"
