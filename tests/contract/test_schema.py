import json
def test_schema_file():
    s=json.load(open("streaming/schemas/event_v1.json")); assert "transaction" in json.dumps(s)
def test_topics():
    t=open("streaming/kafka/topics.yaml").read(); assert "chronos.events.raw" in t and "chronos.dlq" in t
