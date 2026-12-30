from outboundiq.llm import chatml, parse_tool_calls


def test_bad_tool_json_is_ignored():
    assert parse_tool_calls("<tool_call>{oops</tool_call>") == []


def test_missing_last_brace_is_repaired():
    assert parse_tool_calls('<tool_call>{"name": "find_contact", "arguments": {"domain": "x"}</tool_call>')[0]["name"] == "find_contact"


def test_prompt_lists_tools_and_ends_ready_for_the_model():
    prompt = chatml([{"role": "system", "content": "Be brief."}], tools=[{"name": "find_contact"}])
    assert '<tools>\n{"name": "find_contact"}\n</tools>' in prompt
    assert prompt.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n")
