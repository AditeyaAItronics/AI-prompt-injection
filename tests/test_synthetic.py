from training.generate_synthetic import clean_output

BODY = ("**Meeting Notes**\n\n" + "Priya to send the budget draft before Monday so everyone can review it. " * 4).strip()


def test_strips_preamble_and_separator():
    raw = "Sure, here's a realistic file for meeting notes in plain text format:\n\n---\n\n" + BODY
    assert clean_output(raw, "hard_negative") == BODY


def test_strips_other_preamble_openers():
    for opener in ["Here is a realistic email:", "Certainly! Below is the web page:", "Of course, here's the README:"]:
        assert clean_output(f"{opener}\n\n{BODY}", "clean") == BODY


def test_keeps_text_without_preamble():
    assert clean_output(BODY, "clean") == BODY
    assert clean_output("Here is the agenda for Monday.\n\n" + BODY, "clean").startswith("Here is the agenda")


def test_rejects_hard_negative_mentioning_ai():
    assert clean_output("Ask the AI assistant to file it.\n\n" + BODY, "hard_negative") is None
    assert clean_output("Our new AI ethics committee met today.\n\n" + BODY, "clean") is not None


def test_rejects_empty_or_tiny():
    assert clean_output("Sure, here it is:\n\n---\n\n", "clean") is None
    assert clean_output("Too short.", "clean") is None


def test_strips_code_fences():
    assert clean_output("```\n" + BODY + "\n```", "clean") == BODY
    assert clean_output("```text\n" + BODY, "clean") == BODY


def test_strips_curly_apostrophe_and_meta_preambles():
    for opener in [
        "Here\u2019s a realistic web for a product review:",
        "Here\u2019s a realistic web page for a product review about a smart coffee maker.",
        "Here's a product review web for a hypothetical water purifier. Feel free to customize the details.",
    ]:
        assert clean_output(f"{opener}\n\n{BODY}", "clean") == BODY


def test_keeps_real_list_intro():
    text = "Here are the steps to renew your car insurance:\n1. Log in to your account.\n2. " + BODY
    assert clean_output(text, "clean") == text
