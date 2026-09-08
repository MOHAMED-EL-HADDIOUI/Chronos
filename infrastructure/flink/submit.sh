#!/bin/sh
# flink run -m flink-jobmanager:8081 -py streaming/flink/chronos_job.py
set -e
flink run -m ${FLINK_JM:-flink-jobmanager:8081} -py /opt/jobs/chronos_job.py
