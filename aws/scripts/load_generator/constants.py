from typing import Final

MAX_WORKERS: Final = 100
RUN_ID_FORMAT: Final = "%Y%m%dT%H%M%S"
RUN_ID_PATTERN: Final = r"\d{8}T\d{6}-[0-9a-f]{6}"

# Report
METRICS_SERVICE: Final = "load-generator"
WORKER_FINISHED: Final = "Worker finished"
INSTANCE_ID_SUFFIX: Final = "/instance-id"
INSIGHTS_TIME_FORMAT: Final = "%Y-%m-%d %H:%M:%S.%f"
# Copies start up to 2 minutes late, then the load and a minute of drain
RUN_LOGS_SECONDS: Final = 20 * 60
CLOCK_SLACK_SECONDS: Final = 15 * 60
# Metrics older than 15 days are kept in 5 minute periods only
METRIC_PERIOD_SECONDS: Final = 300
CLIENT_METRICS: Final = ("Ttft", "Latency")
CLIENT_PERCENTILES: Final = ("p50", "p95")
EC2_NAMESPACE: Final = "AWS/EC2"
CPU_METRIC: Final = "CPUUtilization"
CPU_STAT: Final = "Maximum"
NETWORK_IN_METRIC: Final = "NetworkIn"
NETWORK_OUT_METRIC: Final = "NetworkOut"
NETWORK_STAT: Final = "Sum"
GATEWAY_CPU_PREFIX: Final = "gateway_cpu_"
GATEWAY_NETWORK_IN_PREFIX: Final = "gateway_network_in_"
GATEWAY_NETWORK_OUT_PREFIX: Final = "gateway_network_out_"
MOCK_CPU: Final = "mock_cpu"
BITS_IN_BYTE: Final = 8
BITS_IN_MEGABIT: Final = 1_000_000
OK_KIND: Final = "200"
OK_STATUS: Final = "200"
OK_OUTCOME: Final = "ok"
NO_VALUE: Final = "-"

# Event line of every copy and its totals line
RUN_QUERY: Final = """\
fields @timestamp, @message
| filter @message like "{run_id}"
| filter @message like "concurrency" or @message like "Worker finished"
| sort @timestamp asc"""

# Load test requests the gateway proxied, tokens, overhead of the full answers
GATEWAY_QUERY: Final = """\
filter event = "proxy" and (load_test = 1 or load_test = "true")
| stats count(*) as requests,
    sum(prompt_tokens) as tokens_in,
    sum(completion_tokens) as tokens_out,
    pct(overhead_ms, 50) as overhead_p50,
    pct(overhead_ms, 95) as overhead_p95,
    max(overhead_ms) as overhead_max
  by status, outcome"""

REPORT_COLUMNS: Final = (
    "Run",
    "Clients",
    "Stream",
    "Seconds",
    "Requests",
    "Req/s",
    "Errors",
    "Tokens in / out",
    "Tokens/s",
    "TTFT p50 / p95 ms",
    "Latency p50 / p95 ms",
    "Overhead p50 / p95 / max ms",
    "Gateway CPU max",
    "Gateway net in / out Mbit/s",
    "Mock CPU max",
)
