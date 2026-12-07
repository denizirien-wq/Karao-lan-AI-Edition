from karaoglan.memory import MemoryStore


def test_memory_remember_list_forget(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite3")
    assert store.remember("Kullanıcı Türkçe yanıt istiyor")
    assert not store.remember("Kullanıcı Türkçe yanıt istiyor")
    assert store.list_facts() == ["Kullanıcı Türkçe yanıt istiyor"]
    assert store.forget("Kullanıcı Türkçe yanıt istiyor")
    assert store.list_facts() == []


def test_memory_rejects_empty_and_oversized(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite3")
    assert not store.remember("   ")
    assert not store.remember("x" * 1001)


def test_memory_persists_between_instances(tmp_path):
    path = tmp_path / "memory.sqlite3"
    MemoryStore(path).remember("Proje adı Karaoğlan")
    assert MemoryStore(path).list_facts() == ["Proje adı Karaoğlan"]
