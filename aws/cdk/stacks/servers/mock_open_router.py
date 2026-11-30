import aws_cdk as cdk
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_ssm as ssm
from constructs import Construct

from stacks.config import Config
from stacks.servers.setup import SERVER_SETUP_COMMANDS


class MockOpenRouterStack(cdk.Stack):
    """EC2 with the OpenRouter mock the load test users are sent to."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: Config,
        vpc: ec2.IVpc,
        deploy_role: iam.IRole,
        description: str,
    ) -> None:
        super().__init__(
            scope=scope,
            id=construct_id,
            description=description,
        )

        security_group = ec2.SecurityGroup(
            scope=self,
            id="LlmGatewayService-mock-open-router-security-group",
            vpc=vpc,
            description="OpenRouter mock: HTTP from the gateway VPC",
            allow_all_outbound=True,
        )
        security_group.add_ingress_rule(
            peer=ec2.Peer.ipv4(cidr_ip=vpc.vpc_cidr_block),
            connection=ec2.Port.tcp(port=config.mock_open_router_port),
            description="Chat completions of the load test users",
        )

        user_data = ec2.UserData.for_linux()
        user_data.add_commands(
            SERVER_SETUP_COMMANDS,
            "export HOME=/root",
            f"git clone {config.repository_url} {config.mock_open_router_dir}",
            f"cd {config.mock_open_router_dir}",
            f"docker compose -f {config.mock_open_router_compose}"
            " up -d --build",
        )

        server_instance = ec2.Instance(
            scope=self,
            id="LlmGatewayService-mock-open-router",
            instance_name=f"{config.resource_prefix}-mock-open-router",
            instance_type=ec2.InstanceType.of(
                instance_class=ec2.InstanceClass.BURSTABLE4_GRAVITON,
                instance_size=config.mock_open_router_size,
            ),
            machine_image=ec2.MachineImage.generic_linux(
                ami_map={config.server_region: config.server_image}
            ),
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PUBLIC),
            security_group=security_group,
            ssm_session_permissions=True,
            require_imdsv2=True,
            block_devices=[
                ec2.BlockDevice(
                    device_name="/dev/xvda",
                    volume=ec2.BlockDeviceVolume.ebs(
                        volume_size=20,
                        volume_type=ec2.EbsDeviceVolumeType.GP3,
                        encrypted=True,
                    ),
                )
            ],
            user_data=user_data,
        )

        iam.Policy(
            scope=self,
            id="LlmGatewayService-mock-open-router-deploy",
            roles=[deploy_role],
            statements=[
                iam.PolicyStatement(
                    actions=["ssm:SendCommand"],
                    resources=[
                        self.format_arn(
                            service="ec2",
                            resource="instance",
                            resource_name=server_instance.instance_id,
                        )
                    ],
                ),
                iam.PolicyStatement(
                    actions=["ssm:GetParameter"],
                    resources=[
                        self.format_arn(
                            service="ssm",
                            resource="parameter",
                            resource_name=(
                                f"{config.mock_open_router_prefix[1:]}/*"
                            ),
                        )
                    ],
                ),
                iam.PolicyStatement(
                    actions=["ssm:DescribeInstanceInformation"],
                    resources=["*"],
                ),
            ],
        )

        ssm.StringParameter(
            scope=self,
            id="LlmGatewayService-mock-open-router-instance-id",
            parameter_name=f"{config.mock_open_router_prefix}/instance-id",
            string_value=server_instance.instance_id,
        )
        ssm.StringParameter(
            scope=self,
            id="LlmGatewayService-mock-open-router-url",
            parameter_name=f"{config.mock_open_router_prefix}/url",
            string_value=(
                f"http://{server_instance.instance_private_ip}"
                f":{config.mock_open_router_port}/api/v1"
            ),
        )
