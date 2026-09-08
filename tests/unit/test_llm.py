import asyncio,sys,os; sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages"))
os.environ.pop("LLM_API_KEY",None)
from chronos_common.llm import generate, build_prompt
def test_no_key_returns_none():
    assert asyncio.run(generate({},{}, {},[])) is None
def test_prompt_budget_and_pii():
    p = build_prompt({"email":"a@b.com"}, {"x":1}, {}, []); assert "a@b.com" not in p and len(p) <= 6000
