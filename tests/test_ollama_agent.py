import pytest

from exovet_agentbench.ollama_agent import OllamaDecisionAgent


def test_parse_request_action():
    response = '{"action":"request","group":"stellar_context"}'
    assert OllamaDecisionAgent.parse_action(response, ["stellar_context"]) == "stellar_context"


def test_parse_stop_action():
    assert OllamaDecisionAgent.parse_action('{"action":"stop"}', ["stellar_context"]) is None


def test_parse_rejects_unavailable_group():
    with pytest.raises(ValueError):
        OllamaDecisionAgent.parse_action('{"action":"request","group":"hidden_data"}', ["stellar_context"])


def test_parse_rejects_non_json():
    with pytest.raises(ValueError):
        OllamaDecisionAgent.parse_action("I think we should inspect the star.", ["stellar_context"])


def test_cost_aware_prompt_adds_objective_only_in_that_condition():
    from exovet_agentbench.ollama_agent import COST_AWARE_OBJECTIVE, OllamaDecisionAgent

    args = (["transit_geometry"], ["signal_metrics"], 3.0, 0.97, {"koi_model_snr": 12.0})
    neutral = OllamaDecisionAgent(prompt_style="neutral").build_prompt(*args)
    cost_aware = OllamaDecisionAgent(prompt_style="cost_aware").build_prompt(*args)
    assert not set(COST_AWARE_OBJECTIVE) & set(neutral["rules"])
    assert cost_aware["rules"][:len(COST_AWARE_OBJECTIVE)] == COST_AWARE_OBJECTIVE
    assert {k: v for k, v in neutral.items() if k != "rules"} == {k: v for k, v in cost_aware.items() if k != "rules"}


def test_unknown_prompt_style_is_rejected():
    import pytest
    from exovet_agentbench.ollama_agent import OllamaDecisionAgent

    with pytest.raises(ValueError):
        OllamaDecisionAgent(prompt_style="friendly")


def test_reversed_group_order_changes_only_the_listing_order():
    from exovet_agentbench.ollama_agent import OllamaDecisionAgent

    args = (["transit_geometry", "fit_quality", "stellar_context"], ["signal_metrics"], 2.0, 0.6, {"koi_model_snr": 12.0})
    default = OllamaDecisionAgent(prompt_style="cost_aware").build_prompt(*args)
    reverse = OllamaDecisionAgent(prompt_style="cost_aware", group_order="reversed").build_prompt(*args)
    assert reverse["available_groups"] == ["stellar_context", "fit_quality", "transit_geometry"]
    assert list(reverse["available_group_costs"]) == reverse["available_groups"]
    assert list(reverse["available_group_fields"]) == reverse["available_groups"]
    assert reverse["available_group_costs"] == default["available_group_costs"]
    assert {k: v for k, v in reverse.items() if not k.startswith("available")} == \
        {k: v for k, v in default.items() if not k.startswith("available")}


def test_unknown_group_order_is_rejected():
    import pytest
    from exovet_agentbench.ollama_agent import OllamaDecisionAgent

    with pytest.raises(ValueError):
        OllamaDecisionAgent(group_order="shuffled")
