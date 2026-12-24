from app.core.nlp import analyze_maintenance_text


def test_critical_french_work_order():
    result = analyze_maintenance_text(
        "Urgence: le moteur EQ-204 est arrêté, surchauffe et fumée. Production bloquée."
    )
    assert result["language"] == "fr"
    assert result["suggested_priority"] == "Critique"
    assert result["category"] in {"electrical", "mechanical", "thermal"}
    assert "EQ-204" in result["entities"]["asset_ids"]
    assert "moteur" in result["entities"]["equipment"]
    assert result["sentiment"] == "negative"


def test_routine_english_work_order():
    result = analyze_maintenance_text(
        "Inspect compressor CMP-12 and calibrate the pressure sensor during routine maintenance."
    )
    assert result["language"] == "en"
    assert result["category"] in {"hydraulic", "automation"}
    assert result["suggested_priority"] == "Basse"
    assert "CMP-12" in result["entities"]["asset_ids"]


def test_pipeline_is_deterministic():
    text = "Pump PUMP-4 has an oil leak and is stopped."
    assert analyze_maintenance_text(text) == analyze_maintenance_text(text)
