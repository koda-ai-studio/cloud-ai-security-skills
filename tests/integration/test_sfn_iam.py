"""AWS-required wildcard exceptions must not hide new broad grants."""

from __future__ import annotations

import re

import pytest

from scripts.validate_sfn_iam import INFRA, validate

TF = (INFRA / "terraform/main.tf").read_text()
CFN = (INFRA / "cloudformation.yaml").read_text()


def test_templates_keep_only_required_wildcard_actions():
    validate(TF, CFN)


@pytest.mark.parametrize("action", ["logs:PutLogEvents", "logs:*", "iam:DeleteUser", "*"])
def test_terraform_exception_rejects_added_grants(action):
    changed = TF.replace('"logs:CreateLogDelivery",', f'"{action}", "logs:CreateLogDelivery",')
    with pytest.raises(ValueError):
        validate(changed, CFN)


def test_cloudformation_rejects_added_grant():
    changed = CFN.replace(
        "- logs:CreateLogDelivery",
        "- logs:PutLogEvents\n                  - logs:CreateLogDelivery",
    )
    with pytest.raises(ValueError):
        validate(TF, changed)


def test_duplicate_exception_statement_is_rejected():
    changed = re.sub(r'Sid\s*=\s*"XRayTracing"', 'Sid = "CloudWatchLogs"', TF)
    assert changed != TF
    with pytest.raises(ValueError):
        validate(changed, CFN)


def test_missing_literal_policy_fails_closed():
    with pytest.raises(ValueError):
        validate("", CFN)


def test_extra_array_wildcard_is_rejected():
    changed = TF.replace(
        "Resource = [aws_lambda_function.parser.arn, aws_lambda_function.worker.arn]",
        'Resource = ["*"]',
    )
    with pytest.raises(ValueError):
        validate(changed, CFN)


def test_python_yaml_tag_is_never_executed(tmp_path):
    marker = tmp_path / "must-not-exist"
    payload = CFN + f'\nIgnored: !!python/object/apply:os.system ["touch {marker}"]\n'
    validate(TF, payload)
    assert not marker.exists()


@pytest.mark.parametrize("target", ["terraform", "cloudformation"])
@pytest.mark.parametrize(
    "change", ["trust", "payload", "lambda", "dynamic_action", "extra_policy", "role"]
)
def test_sfn_boundaries_fail_closed(target, change):
    tf, cfn = TF, CFN
    if target == "terraform":
        before, after = {
            "trust": ("stateMachine:iam-departures-pipeline", "stateMachine:*"),
            "role": ("role_arn = aws_iam_role.sfn.arn", "role_arn = aws_iam_role.worker.arn"),
            "payload": ("include_execution_data = false", "include_execution_data = true"),
            "lambda": ("aws_lambda_function.worker.arn]", '"*"]'),
            "dynamic_action": ('"logs:CreateLogDelivery",', 'var.extra, "logs:CreateLogDelivery",'),
            "extra_policy": (
                'name = "iam-departures-sfn-role"',
                'name = "iam-departures-sfn-role"\n  managed_policy_arns = [var.other_policy]',
            ),
        }[change]
        tf = tf.replace(before, after)
        assert tf != TF
    else:
        before, after = {
            "trust": ("stateMachine:iam-departures-pipeline", "stateMachine:*"),
            "role": ("RoleArn: !GetAtt StepFunctionRole.Arn", "RoleArn: !GetAtt OtherRole.Arn"),
            "payload": ("IncludeExecutionData: false", "IncludeExecutionData: true"),
            "lambda": ("- !GetAtt ParserFunction.Arn", "- '*'"),
            "dynamic_action": (
                "- logs:CreateLogDelivery",
                "- !Ref ExtraAction\n                  - logs:CreateLogDelivery",
            ),
            "extra_policy": (
                "- PolicyName: StepFunctionPolicy",
                "- PolicyName: Other\n        - PolicyName: StepFunctionPolicy",
            ),
        }[change]
        cfn = cfn.replace(before, after)
        assert cfn != CFN
    with pytest.raises(ValueError):
        validate(tf, cfn)


@pytest.mark.parametrize("change", ["expires=2099-01-01", "expires=2000-01-01", ""])
def test_sfn_exception_window_cannot_be_changed_silently(change):
    with pytest.raises(ValueError, match="exception"):
        validate(TF.replace("expires=2027-03-05", change, 1), CFN)


def test_exception_must_be_on_reviewed_policy():
    comment = next(line for line in TF.splitlines() if "ignore[TF-SEC-004]" in line)
    moved = TF.replace(comment, "", 1) + "\n" + comment + '\nResource = "*"\n'
    with pytest.raises(ValueError, match="exception"):
        validate(moved, CFN)


def test_exception_requires_review_on_expiry():
    from datetime import datetime, timezone
    from unittest.mock import patch

    with patch("scripts.validate_sfn_iam.datetime") as clock:
        clock.now.return_value = datetime(2027, 3, 5, tzinfo=timezone.utc)
        with pytest.raises(ValueError, match="review"):
            validate(TF, CFN)
