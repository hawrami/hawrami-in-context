from hic import pack, run_eval, tokens


def test_ids_are_unique_and_render_is_stable(entries):
    ids = [e["id"] for e in entries]
    assert len(ids) == len(set(ids)) > 4000
    assert pack.digest(pack.render(entries)) == pack.digest(pack.render(pack.load(sample=True)))


def test_subsets_are_nested_and_within_budget(entries):
    a, b = (pack.subset(entries, n, tokens.estimate) for n in (8_000, 32_000))
    assert {e["id"] for e in a} <= {e["id"] for e in b}
    assert sum(tokens.estimate(e["text"]) for e in b) <= 32_000


def test_sample_holds_only_open_sources(entries):
    open_ = {b["key"] for b in pack.manifest() if b["publish"]}
    assert {e["block"] for e in entries} <= open_


def test_every_block_records_its_licence():
    for b in pack.manifest():
        assert b["source"] and b["licence"] and isinstance(b["publish"], bool), b["key"]


def test_ablations_name_real_blocks():
    keys = {b["key"] for b in pack.manifest()}
    assert all(v <= keys for v in run_eval.ABLATE.values())
