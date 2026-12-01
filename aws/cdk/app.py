import aws_cdk as cdk

from stacks.config import Config
from stacks.layers.common import CommonLayerStack
from stacks.load_generator.bucket import LoadGeneratorBucketStack
from stacks.load_generator.lambda_ import LoadGeneratorLambdaStack
from stacks.logs import LogsStack
from stacks.servers.gateway import ServersStack
from stacks.servers.mock_open_router import MockOpenRouterStack

app = cdk.App()
config = Config()

# Layers
common_layer = CommonLayerStack(
    scope=app,
    construct_id=f"{config.resource_prefix}-layers-common",
    config=config,
    description="Common Lambda layer for the LLM gateway service",
)

# Load generator keys, written by the gateway servers
load_generator_bucket = LoadGeneratorBucketStack(
    scope=app,
    construct_id=f"{config.resource_prefix}-load-generator-bucket",
    config=config,
    description="Load generator: private bucket with the test users keys",
)

# Gateway
logs_stack = LogsStack(
    scope=app,
    construct_id=f"{config.resource_prefix}-logs",
    config=config,
    description="Gateway logs: log group, request metrics, Insights query",
)
servers_stack = ServersStack(
    scope=app,
    construct_id=f"{config.resource_prefix}-servers",
    config=config,
    description="Gateway servers: EC2 with Docker, HTTPS by Caddy, CD role",
)
servers_stack.add_stack_dependency(logs_stack)
servers_stack.add_stack_dependency(load_generator_bucket)

# Load test stand: OpenRouter mock and load generator
if config.load_test_stand:
    MockOpenRouterStack(
        scope=app,
        construct_id=f"{config.resource_prefix}-mock-open-router",
        config=config,
        vpc=servers_stack.vpc,
        deploy_role=servers_stack.deploy_role,
        description="OpenRouter mock: EC2 answering the load test users",
    )
    load_generator = LoadGeneratorLambdaStack(
        scope=app,
        construct_id=f"{config.resource_prefix}-load-generator",
        config=config,
        description="Load generator: Lambda sending chat completions",
    )
    load_generator.add_stack_dependency(common_layer)
    load_generator.add_stack_dependency(load_generator_bucket)
    load_generator.add_stack_dependency(servers_stack)

app.synth()
