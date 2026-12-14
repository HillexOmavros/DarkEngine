from darkengine.storage import Storage, user_data_dir


def test_roundtrip(tmp_path):
    store = Storage("test-game", folder=tmp_path)
    assert store.load() == {}  # nothing saved yet
    assert store.save({"level": 2, "coins": 41})
    assert store.load() == {"level": 2, "coins": 41}
    assert store.save({"level": 3})
    assert store.load() == {"level": 3}  # replaced, not merged


def test_corrupt_file_reads_empty(tmp_path):
    store = Storage("test-game", folder=tmp_path)
    store.path.write_text("{not json", encoding="utf-8")
    assert store.load() == {}
    store.path.write_text("[1, 2]", encoding="utf-8")  # valid JSON, not an object
    assert store.load() == {}


def test_filename_and_nested_folder(tmp_path):
    store = Storage("test-game", filename="run1.json", folder=tmp_path / "saves")
    store.save({"best": 12.5})
    assert (tmp_path / "saves" / "run1.json").exists()
    assert store.load() == {"best": 12.5}


def test_user_data_dir_is_app_specific():
    folder = user_data_dir("my-app")
    assert folder.name == "my-app"
    assert folder.is_absolute()
