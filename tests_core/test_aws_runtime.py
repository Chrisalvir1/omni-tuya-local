"""Behavioral coverage for the async AWS port; no cloud credentials/network."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from botocore.awsrequest import AWSResponse
from botocore.retries.standard import RetryContext, MaxAttemptsSeeder
from aiobotocore.config import AioConfig
from aiobotocore.session import get_session
from aiobotocore.retries.standard import AioRetryHandler, AioStandardRetryConditions, register_retry_handler


@pytest.mark.asyncio
async def test_presigned_post_preserves_caller_conditions():
    conditions = [{"bucket": "test-bucket"}]
    async with get_session().create_client('s3', region_name='us-east-1',
            aws_access_key_id='test', aws_secret_access_key='test',
            config=AioConfig(signature_version='s3v4')) as client:
        result = await client.generate_presigned_post('test-bucket', 'object', Conditions=conditions)
    assert conditions == [{"bucket": "test-bucket"}]
    assert 'policy' in result['fields']


@pytest.mark.asyncio
async def test_choose_signer_event_includes_operation_name():
    events = []
    async with get_session().create_client('sts', region_name='us-east-1',
            aws_access_key_id='test', aws_secret_access_key='test') as client:
        def observe(**kwargs):
            events.append(kwargs['operation_name'])
        client.meta.events.register('choose-signer.sts.GetCallerIdentity', observe)
        await client.generate_presigned_url('get_caller_identity')
    assert events == ['GetCallerIdentity']


@pytest.mark.asyncio
async def test_unmodeled_429_is_retryable():
    context = RetryContext(attempt_number=1, operation_model=None,
        http_response=AWSResponse('https://test.invalid', 429, {}, None),
        parsed_response={'Error': {'Code': 'UnknownError'}})
    assert await AioStandardRetryConditions().is_retryable(context)


def test_default_retry_registration_seeds_attempts():
    client = SimpleNamespace(meta=SimpleNamespace(
        service_model=SimpleNamespace(service_id=SimpleNamespace(hyphenize=lambda: 'dynamodb')),
        events=Mock()), _endpoint=SimpleNamespace(http_session=object()))
    register_retry_handler(client)
    assert client.meta.events.register.call_args_list[0].args[0] == 'request-created.dynamodb'
    request = SimpleNamespace(context={})
    MaxAttemptsSeeder(4).seed_max_attempts(request)
    assert request.context == {}


@pytest.mark.asyncio
async def test_exhausted_long_polling_quota_awaits_backoff():
    context = Mock()
    policy = Mock(should_retry=AsyncMock(return_value=True))
    policy.compute_retry_delay.return_value = 0.1
    adapter = Mock()
    adapter.create_retry_context.return_value = context
    quota = Mock()
    quota.acquire_retry_quota.return_value = False
    sleep = AsyncMock()
    handler = AioRetryHandler(policy, adapter, quota, service_name='sqs', sleep=sleep)
    handler._is_long_polling_operation = Mock(return_value=True)
    assert await handler.needs_retry() is False
    sleep.assert_awaited_once_with(0.1)


def test_updated_runtime_requirements_match_all_core_manifests():
    """Loading an unrelated integration must not request an obsolete exact pin."""
    import json
    from importlib.metadata import version
    from pathlib import Path
    from packaging.requirements import Requirement
    import homeassistant
    adapted = {'numpy', 'cryptography', 'pyopenssl', 'boto3', 'botocore',
        'aiobotocore', 'acme', 'astral', 'bcrypt', 'cronsim', 'httpx2',
        'httpcore2', 'python-dateutil', 'pyyaml', 'truststore', 'uv',
        'pyotp', 'hass-nabucasa', 'av', 'pyturbojpeg', 'ha-ffmpeg',
        'audioop-lts', 'python-slugify', 'sqlalchemy', 'zeroconf', 'snitun'}
    for manifest in (Path(homeassistant.__file__).parent / 'components').glob('*/manifest.json'):
        for spec in json.loads(manifest.read_text()).get('requirements', []):
            requirement = Requirement(spec)
            if requirement.name.lower() not in adapted:
                continue
            if requirement.marker and not requirement.marker.evaluate():
                continue
            assert requirement.specifier.contains(version(requirement.name), prereleases=True), (
                manifest.parent.name, spec, version(requirement.name))
