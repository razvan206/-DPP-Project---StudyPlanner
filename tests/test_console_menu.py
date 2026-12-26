import main
from studyplanner import storage, ui
from studyplanner.settings import DEFAULT_AVAILABILITY


def test_menu_accepts_study_plan_option(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "8")

    assert ui.show_menu() == 8
    assert "8. genereaza planul saptamanal" in capsys.readouterr().out


def test_main_opens_plan_without_asking_for_a_task(monkeypatch):
    options = iter([8, 0])
    shown_plans = []

    monkeypatch.setattr(main, "load_tasks", lambda: [])
    monkeypatch.setattr(main.ui, "show_menu", lambda: next(options))
    monkeypatch.setattr(main.ui, "show_study_plan", shown_plans.append)

    main.main()

    assert shown_plans == [[]]

#verif daca utilizatorul este intrebat o singura dataa despre disponibilitate
def test_plan_asks_for_availability_only_once(tmp_path, monkeypatch, capsys):
    file_path = tmp_path / "availability.json"
    monkeypatch.setattr(storage, "AVAILABILITY_FILE", file_path)
    answers = iter(["75", "0", "0", "0", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    ui.show_study_plan([])
    ui.show_study_plan([])

    assert storage.load_availability()["mon"] == 75
    output = capsys.readouterr().out
    assert output.count("disponibil: 75 min") == 2
    assert output.count("timp pentru sesiuni complete: 60 min") == 2
    assert output.count("disponibil: 0 min") == 12

#verifica daca optiunea 9 permite  modificarea disponibilitatii
def test_edit_availability_from_menu(tmp_path, monkeypatch):
    file_path = tmp_path / "availability.json"
    monkeypatch.setattr(storage, "AVAILABILITY_FILE", file_path)
    monkeypatch.setattr(main, "load_tasks", lambda: [])
    storage.save_availability(DEFAULT_AVAILABILITY)
    answers = iter(["9", "abc", "-1", "1441", "45", "", "", "", "", "", "", "0"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    main.main()

    expected = DEFAULT_AVAILABILITY.copy()
    expected["mon"] = 45
    assert storage.load_availability() == expected

#verif daca anularea pastreaza preferintele vechi
def test_cancel_availability_changes(tmp_path, monkeypatch):
    file_path = tmp_path / "availability.json"
    monkeypatch.setattr(storage, "AVAILABILITY_FILE", file_path)
    storage.save_availability(DEFAULT_AVAILABILITY)
    answers = iter(["15", "q"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    ui.get_availability(edit=True)

    assert storage.load_availability() == DEFAULT_AVAILABILITY
