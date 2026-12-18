from firewall.segment import split_segments


def test_paragraphs_become_segments_with_exact_offsets():
    text = "Hello Bob,\nthe meeting moved.\n\n  Thanks, Alice  \n\n\nP.S. bring snacks"
    segs = split_segments(text)
    assert [s.text for s in segs] == [
        "Hello Bob,\nthe meeting moved.",
        "Thanks, Alice",
        "P.S. bring snacks",
    ]
    for s in segs:
        assert text[s.start:s.end] == s.text


def test_long_paragraph_is_chunked_by_words():
    text = " ".join(f"w{i}" for i in range(25))
    segs = split_segments(text, max_words=10)
    assert [len(s.text.split()) for s in segs] == [10, 10, 5]
    for s in segs:
        assert text[s.start:s.end] == s.text


def test_empty_and_whitespace_give_no_segments():
    assert split_segments("") == []
    assert split_segments("   \n\n  \n") == []


def test_segments_are_in_order_and_do_not_overlap():
    text = "a b c\n\nd e f g h\n\ni"
    segs = split_segments(text, max_words=2)
    for prev, nxt in zip(segs, segs[1:]):
        assert prev.end <= nxt.start
