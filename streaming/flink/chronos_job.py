"""PyFlink production job (Kafka→enrich→keyed tumbling windows→Kafka).
Local python processor stays default; run this with: flink run -py chronos_job.py
Requires: apache-flink + flink-connector-kafka."""
def build(env=None):
    from pyflink.datastream import StreamExecutionEnvironment
    from pyflink.datastream.connectors.kafka import KafkaSource, KafkaSink, KafkaRecordSerializationSchema
    from pyflink.common.serialization import SimpleStringSchema
    from pyflink.datastream.window import TumblingEventTimeWindows
    from pyflink.common.time import Time
    import json
    env = env or StreamExecutionEnvironment.get_execution_environment()
    src = KafkaSource.builder().set_bootstrap_servers("redpanda:9092").set_topics("chronos.events.raw") \
        .set_group_id("chronos-flink-v1").set_value_only_deserializer(SimpleStringSchema()).build()
    ds = env.from_source(src)
    enriched = ds.map(lambda s: json.dumps({**json.loads(s), "enriched": True}))
    vel = enriched.key_by(lambda s: json.loads(s).get("entity_id","x")) \
        .window(TumblingEventTimeWindows.of(Time.minutes(5))).reduce(lambda a,b: b)
    sink = KafkaSink.builder().set_bootstrap_servers("redpanda:9092") \
        .set_record_serializer(KafkaRecordSerializationSchema.builder().set_topic("chronos.events.enriched").set_value_serialization_schema(SimpleStringSchema()).build()).build()
    vel.sink_to(sink)
    return env
if __name__ == "__main__": build().execute("chronos-flink-v1")
