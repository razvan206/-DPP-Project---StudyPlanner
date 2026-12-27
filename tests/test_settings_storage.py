import pytest

from studyplanner.settings import DEFAULT_WEIGHTS, default_settings
from studyplanner.storage import load_settings, save_settings


def test_load_settings_returns_defaults_when_file_is_missing(tmp_path):
    settings = load_settings(tmp_path / "settings.json")

    assert settings == default_settings()


def test_save_and_load_settings_normalizes_weights(tmp_path):
    file_path = tmp_path / "data" / "settings.json"
    save_settings(
        {
            "weights": {"U": 1, "I": 1, "D": 1, "L": 1},
            "subject_multipliers": {"POO": 1.5},
        },
        file_path,
    )

    settings = load_settings(file_path)

    assert settings["weights"] == {"U": 0.25, "I": 0.25, "D": 0.25, "L": 0.25}
    assert settings["subject_multipliers"] == {"POO": 1.5}


def test_save_settings_rejects_all_zero_weights(tmp_path):
    with pytest.raises(ValueError):
        save_settings(
            {
                "weights": {name: 0 for name in DEFAULT_WEIGHTS},
                "subject_multipliers": {},
            },
            tmp_path / "settings.json",
        )


def test_load_settings_rejects_invalid_subject_multiplier(tmp_path):
    file_path = tmp_path / "settings.json"
    file_path.write_text(
        '{"weights": {}, "subject_multipliers": {"POO": 0}}',
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_settings(file_path)
