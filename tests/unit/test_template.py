"""Static checks on template.yaml: IAM actions and CORS must cover what the handlers actually call.

Moto does not enforce IAM, so the other tests cannot catch a missing permission; these can.
"""
from pathlib import Path

import yaml


class _CfnLoader(yaml.SafeLoader):
    pass


def _any_tag(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


_CfnLoader.add_multi_constructor("!", _any_tag)
TEMPLATE = yaml.load((Path(__file__).parents[2] / "template.yaml").read_text(), Loader=_CfnLoader)


def _actions(function, table):
    found = set()
    for policy in TEMPLATE["Resources"][function]["Properties"]["Policies"]:
        for st in policy["Statement"]:
            res = st["Resource"] if isinstance(st["Resource"], list) else [st["Resource"]]
            if any(table in str(r) for r in res):
                acts = st["Action"] if isinstance(st["Action"], list) else [st["Action"]]
                found.update(acts)
    return found


def test_parser_can_read_and_update_resume_records():
    assert {"dynamodb:GetItem", "dynamodb:UpdateItem"} <= _actions("ParserFunction", "ResumesTable")


def test_resumes_function_can_shortlist():
    assert "dynamodb:UpdateItem" in _actions("ResumesFunction", "ResumesTable")


def test_cors_allows_every_http_method_used_by_routes():
    methods = set(TEMPLATE["Resources"]["HttpApi"]["Properties"]["CorsConfiguration"]["AllowMethods"])
    used = {
        ev["Properties"]["Method"].upper()
        for res in TEMPLATE["Resources"].values()
        if res.get("Type") == "AWS::Serverless::Function"
        for ev in res["Properties"].get("Events", {}).values()
        if ev["Type"] == "HttpApi"
    }
    assert used <= methods, f"CORS is missing: {used - methods}"
