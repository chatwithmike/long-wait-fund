"""Compact JSON dump of a LightGBM multiclass booster, plus a reference evaluator.

A leaf is a number. A split is [feature, threshold, left, right, default_left, missing]
with missing: 0 = none, 1 = zero, 2 = NaN. Tree i adds to class i % num_class.
"""
import math

MISSING = {"None": 0, "Zero": 1, "NaN": 2}


def _node(node):
    if "leaf_value" in node:
        return node["leaf_value"]
    if node["decision_type"] != "<=":
        raise ValueError("only numeric '<=' splits can be exported")
    return [
        node["split_feature"], node["threshold"],
        _node(node["left_child"]), _node(node["right_child"]),
        int(node["default_left"]), MISSING[node["missing_type"]],
    ]


def export_model(booster, features, placeholder):
    dump = booster.dump_model()
    return {
        "format": 1,
        "placeholder": placeholder,
        "num_class": dump["num_class"],
        "features": features,
        "trees": [_node(t["tree_structure"]) for t in dump["tree_info"]],
    }


def _leaf(node, x):
    while isinstance(node, list):
        feature, threshold, left, right, default_left, missing = node
        value = x[feature]
        if math.isnan(value) and missing != 2:
            value = 0.0
        if (missing == 1 and abs(value) <= 1e-35) or (missing == 2 and math.isnan(value)):
            node = left if default_left else right
        else:
            node = left if value <= threshold else right
    return node


def evaluate_model(model, x):
    """Class probabilities for one feature vector."""
    raw = [0.0] * model["num_class"]
    for i, tree in enumerate(model["trees"]):
        raw[i % model["num_class"]] += _leaf(tree, x)
    top = max(raw)
    exp = [math.exp(v - top) for v in raw]
    total = sum(exp)
    return [v / total for v in exp]
