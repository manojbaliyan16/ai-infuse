from summarizer.answering.presets import PRESETS
from summarizer.answering.samples import SAMPLES
from summarizer.screen.ui import FOOTER_HTML, HEADER_HTML, build_app
from summarizer.screen.view import render_empty_html


def components_by_id(demo):
    config = demo.get_config_file()
    return {c["props"]["elem_id"]: c for c in config["components"] if c["props"].get("elem_id")}


def test_the_key_box_is_a_password_field_with_a_label():
    key = components_by_id(build_app())["api-key"]
    assert key["props"]["type"] == "password" and key["props"]["label"] == "API key"


def test_there_is_one_tile_per_role_in_order_and_general_is_selected():
    roles = components_by_id(build_app())["roles"]["props"]
    assert [label for label, _ in roles["choices"]] == [p.label for p in PRESETS.values()]
    assert [value for _, value in roles["choices"]] == list(PRESETS)
    assert roles["value"] == "general"


def test_the_three_providers_are_offered_with_groq_first():
    provider = components_by_id(build_app())["provider"]["props"]
    assert [value for _, value in provider["choices"]] == ["groq", "openai", "anthropic"]
    assert provider["value"] == "groq"


def test_there_is_one_box_for_a_link_or_article_text():
    box = components_by_id(build_app())["source"]["props"]
    assert box["label"] == "Page link or article text"
    assert "example.com" in box["placeholder"] and "https://" not in box["placeholder"]


def test_the_text_box_stops_growing_so_a_long_article_does_not_push_the_buttons_away():
    box = components_by_id(build_app())["source"]["props"]
    assert box["lines"] == 6 and box["max_lines"] == 6


def test_there_are_four_personality_buttons_and_professional_is_selected():
    tone = components_by_id(build_app())["tone"]["props"]
    assert [v for _, v in tone["choices"]] == ["friendly", "snarky", "eli5", "professional"]
    assert tone["value"] == "professional"


def test_there_is_one_sample_button_per_sample_page():
    parts = components_by_id(build_app())
    assert [parts[f"sample-{k}"]["props"]["value"] for k in SAMPLES] == [s.label for s in SAMPLES.values()]


def test_generate_is_the_primary_button_and_download_starts_disabled():
    parts = components_by_id(build_app())
    assert parts["generate"]["props"]["variant"] == "primary"
    assert parts["download"]["props"]["interactive"] is False


def test_the_page_starts_with_the_empty_state():
    assert components_by_id(build_app())["result"]["props"]["value"] == render_empty_html()


def test_the_page_can_start_with_another_screen_for_previews():
    assert components_by_id(build_app(initial_html="<p>hi</p>"))["result"]["props"]["value"] == "<p>hi</p>"


def test_analytics_are_off_and_there_is_no_flag_button():
    demo = build_app()
    config = demo.get_config_file()
    assert config.get("analytics_enabled") is False
    assert not any("flag" in str(c["props"].get("value", "")).lower() for c in config["components"])


def test_the_footer_states_the_privacy_and_accuracy_limits():
    assert "not saved" in FOOTER_HTML and "misread a quote" in FOOTER_HTML


def test_the_brand_is_the_one_top_level_heading():
    assert HEADER_HTML.count("<h1") == 1 and "AI Cited Summarizer" in HEADER_HTML.split("</h1>")[0]


def test_the_browser_tab_title_is_the_app_name():
    assert build_app().title == "AI Cited Summarizer"
