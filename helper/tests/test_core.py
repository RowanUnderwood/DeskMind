"""Core checks without ComfyUI or NInfer:  .venv\\Scripts\\python -m tests.test_core"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

from mindserver import dither as D  # noqa: E402
from mindserver import tpi  # noqa: E402
from mindserver.store import Store, file_slug, make_title  # noqa: E402


def sample() -> Image.Image:
    folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples")
    return Image.open(os.path.join(folder, sorted(os.listdir(folder))[0]))


def test_tpi_roundtrip():
    img = sample()
    for mode in ("640", "320"):
        s = D.DitherSettings(engine="pillow", mode=mode)
        idx, th = D.convert(img, s), D.thumbnail(img, s)
        data = tpi.build("1A2B3C4D", mode, idx, th, "A title é", "a prompt ░ with  spaces", 123456789)
        info = tpi.parse(data)
        w, h = D.MODES[mode]
        tw, tht = D.THUMB[mode]
        assert (info.width, info.height, info.thumb_w, info.thumb_h) == (w, h, tw, tht)
        assert info.id == "1A2B3C4D" and info.mode == mode and info.seed == 123456789
        assert info.title == "A title é" and info.prompt == "a prompt ░ with spaces"
        assert (D.unpack(info.image, w, h) == idx).all()
        assert (D.unpack(info.thumb, tw, tht) == th).all()
        assert len(data) == 128 + len(info.prompt) + w * h // 2 + tw * tht // 2
        print(f"tpi {mode}: {len(data)} bytes ok")


def test_pack_bits():
    import numpy as np
    rng = np.random.default_rng(1)
    for bits, w in ((4, 640), (2, 320), (1, 640)):
        idx = rng.integers(0, 1 << bits, (200, w), dtype=np.uint8)
        data = D.pack(idx, bits)
        assert len(data) == w * 200 * bits // 8
        assert (D.unpack(data, w, 200, bits) == idx).all()
    # Leftmost pixel in the high bits, as the CGA expects
    assert D.pack(np.array([[1, 2, 3, 0]], dtype=np.uint8), 2) == bytes([0b01101100])
    assert D.pack(np.array([[1, 0, 0, 0, 0, 0, 0, 1]], dtype=np.uint8), 1) == bytes([0x81])
    print("pack bits ok")


def test_cga_choose():
    s = D.DitherSettings(engine="pillow", mode="cga")
    # Flat cyan/magenta/white bands on black: palette 1 bright (11/13/15), background black
    bands = Image.new("RGB", (400, 300))
    for i, c in enumerate([(0, 0, 0), (85, 255, 255), (255, 85, 255), (255, 255, 255)]):
        bands.paste(c, (i * 100, 0, i * 100 + 100, 300))
    layout, pal, bg, _ = D.cga_choose(bands, s)
    assert (layout, pal, bg) == ("cga4", 3, 0), (layout, pal, bg)
    # Green/red/yellow on blue: palette 0 bright with a blue background
    bands2 = Image.new("RGB", (400, 300))
    for i, c in enumerate([(0, 0, 170), (85, 255, 85), (255, 85, 85), (255, 255, 85)]):
        bands2.paste(c, (i * 100, 0, i * 100 + 100, 300))
    assert D.cga_choose(bands2, s)[:3] == ("cga4", 1, 1)
    # A grey gradient: black and white wins
    grad = Image.linear_gradient("L").resize((400, 300)).convert("RGB")
    assert D.cga_choose(grad, s)[0] == "cga2"
    # Overrides
    assert D.cga_choose(bands, D.DitherSettings(mode="cga", cga_choice="mono"))[0] == "cga2"
    assert D.cga_choose(grad, D.DitherSettings(mode="cga", cga_choice="2: x", cga_bg=1))[:3] == ("cga4", 2, 1)
    assert D.cga_choose(bands, D.DitherSettings(mode="cga", cga_mode5=False))[1] < 4
    print("cga choose ok")


def test_tpi_cga():
    img = sample()
    for choice, layout in (("auto", None), ("1: x", "cga4"), ("mono", "cga2")):
        s = D.DitherSettings(engine="pillow", mode="cga", cga_choice=choice)
        d, th = D.render(img, s), D.thumbnail(img, s)
        assert th.shape == (50, 160) and th.max() <= 1
        assert d.layout == (layout or d.layout)
        assert d.idx.shape == ((200, 320) if d.layout == "cga4" else (200, 640))
        assert d.idx.max() < len(d.rgb)
        data = tpi.build("CAFE0001", d.layout, d.idx, th, "CGA", "a prompt", 7, None, d.cga_pal, d.cga_color)
        info = tpi.parse(data)
        assert info.mode == "cga" and info.layout == d.layout
        assert (info.cga_pal, info.cga_color) == (d.cga_pal, d.cga_color)
        assert (info.image_idx() == d.idx).all() and (info.thumb_idx() == th).all()
        assert info.rgb(s) == d.rgb
        assert len(info.thumb) == 1000 and len(info.image) == 16000          # both CGA layouts
        print(f"tpi cga {choice}: {d.describe()}")


def test_prompts_cga():
    from mindserver.chat import PROMPTS, load_prompt
    for name in ("chat", "enhance", "vision"):
        tandy, cga = load_prompt(name), load_prompt(name, "cga")
        assert tandy != cga and "CGA" in cga and "CGA" not in tandy.split("Tandy Video II")[0]
        assert load_prompt(name, "640") == tandy
    assert "{date}" in load_prompt("chat", "cga") and "{image_id}" in load_prompt("vision", "cga")
    assert all(k in PROMPTS for k in ("chat_cga", "enhance_cga", "vision_cga"))
    print("cga prompts ok")


def test_store():
    with tempfile.TemporaryDirectory() as tmp:
        st = Store(tmp)
        s = D.DitherSettings(engine="pillow")
        meta = st.add(sample(), "A friendly retro computer logo for a 286 AI with a glowing brain", s, seed=42)
        id_ = meta["id"]
        assert len(id_) == 8 and st.exists(id_)
        assert tpi.parse(st.tpi_bytes(id_)).title == meta["title"]
        st.rename(id_, "My logo")
        assert tpi.parse(st.tpi_bytes(id_)).title == "My logo"
        s320 = D.DitherSettings(engine="pillow", mode="320")
        assert tpi.parse(st.tpi_bytes(id_, s320)).mode == "320"
        scga = D.DitherSettings(engine="pillow", mode="cga")
        assert tpi.parse(st.tpi_bytes(id_, scga)).mode == "cga"
        assert os.path.exists(st.tpi_path(id_, "cga"))
        st.rename(id_, "CGA logo")
        assert tpi.parse(st.tpi_bytes(id_, scga)).title == "CGA logo"
        assert tpi.parse(st.tpi_bytes(id_)).mode == "640"          # its own mode is untouched
        assert [m["id"] for m in st.list()] == [id_]
        data = st.tpi_bytes(id_)
        st.delete(id_)
        assert not st.exists(id_) and st.list() == []
        assert os.listdir(tmp) == ["deleted.tomb"], os.listdir(tmp)      # only the deletion record is left
        assert st.deleted.ids() == [id_]
        st.import_tpi(data)                                                # the Tandy uploads it again
        assert st.exists(id_) and st.deleted.ids() == []
        print("store ok")


def test_tombstones():
    """Deletion records: newest first, re-adding moves an ID to the front, a comeback clears it, the
    list is capped, and chats and songs record their deletions too (GET /deleted)."""
    from mindserver.chat import ChatStore
    from mindserver.music import MusicStore
    from mindserver.store import Tombstones
    with tempfile.TemporaryDirectory() as tmp:
        t = Tombstones(tmp, limit=3)
        for i in "ABCD":
            t.add(i * 8)
        assert t.ids() == ["DDDDDDDD", "CCCCCCCC", "BBBBBBBB"], t.ids()        # capped at 3, newest first
        t.add("bbbbbbbb")
        assert t.ids() == ["BBBBBBBB", "DDDDDDDD", "CCCCCCCC"]
        t.discard("DDDDDDDD")
        t.discard("12345678")                                                 # unknown: no error
        assert Tombstones(tmp).ids() == ["BBBBBBBB", "CCCCCCCC"]              # read back from the file
        cs = ChatStore(os.path.join(tmp, "chats"))
        chat = cs.new("hello")
        cs.save(chat)
        assert [c["id"] for c in cs.list()] == [chat["id"]]                  # deleted.tomb isn't a chat
        cs.delete("99999999")                                                 # never existed: not recorded
        cs.delete(chat["id"])
        assert cs.deleted.ids() == [chat["id"]] and cs.list() == []
        cs.save(chat)                                                         # the Tandy syncs it back
        assert cs.deleted.ids() == []
        ms = MusicStore(os.path.join(tmp, "music"))
        sid = ms.add(b"T3P1", b"", b"", {"title": "Tune"})
        ms.delete(sid)
        assert ms.deleted.ids() == [sid]
    print("tombstones ok")


def test_title():
    assert make_title("short") == "short"
    t = make_title("A very long prompt about a beige Tandy 1000 computer with a glowing brain on the screen")
    assert len(t) <= 39 and not t.endswith(" ")
    print("title ok:", t)
    assert file_slug('Dungeon Wraiths: "3D" é!') == "dungeon-wraiths-3d"
    assert file_slug("***") == "picture"


def test_screen_shot():
    for mode in ("640", "320"):
        img = D.screen_shot(D.convert(sample(), D.DitherSettings(engine="pillow", mode=mode)))
        assert img.size == (1280, 960) and img.mode == "RGB"
    print("screen shot ok")


def _stream(pieces):
    from mindserver.text import DrawSplitter, TandyText
    ds, tt, lines = DrawSplitter(), TandyText(), []
    for p in pieces:
        lines += tt.feed(ds.feed(p))
    lines += tt.feed(ds.finish()) + tt.flush()
    text = "".join(l[2:] if l.startswith("T ") else "\n" for l in lines)
    return text, ds.prompts, lines


def test_text_stream():
    reply = ("Sure! **Here** is a `logo` — it’s great \U0001F600.\n\n## Notes\n- one\n- two\n"
             "I'll draw it now. <draw>A beige Tandy 1000 with a glowing brain, bold shapes</draw> Enjoy!")
    for size in (1, 2, 3, 5, 7, 64):                   # every chunking must give the same result
        pieces = [reply[i:i + size] for i in range(0, len(reply), size)]
        text, prompts, lines = _stream(pieces)
        assert prompts == ["A beige Tandy 1000 with a glowing brain, bold shapes"], (size, prompts)
        assert "**" not in text and "`" not in text and "<draw>" not in text and "##" not in text, (size, text)
        assert "Here is a logo - it's great :D." in text, (size, text)
        assert "■ one" in text and "Enjoy!" in text, (size, text)
        text.encode("cp437")
    print("text stream ok:", repr(text))


def test_old_draw_note():
    # Qwen once copied the old history note instead of writing <draw>: it must still draw, and not show
    reply = ("Let's go back to painterly:\n[You drew picture A4B2C3D1: A plump old witch, warm candle light]"
             " Enjoy! [not a picture] <DRAW>second</draw>")
    for size in (1, 2, 3, 5, 7, 64):
        pieces = [reply[i:i + size] for i in range(0, len(reply), size)]
        text, prompts, _ = _stream(pieces)
        assert prompts == ["A plump old witch, warm candle light", "second"], (size, prompts)
        assert "You drew" not in text and "A4B2" not in text, (size, text)
        assert "Let's go back to painterly:" in text and "Enjoy! [not a picture]" in text, (size, text)
    text, prompts, _ = _stream(["Here: [You drew picture 1234ABCD: unclosed at the end"])
    assert prompts == ["unclosed at the end"] and "You drew" not in text, (prompts, text)
    print("old draw note ok")


def test_history():
    from mindserver.chat import ChatEngine

    class FakeStore:
        def exists(self, i):
            return i == "AABBCCDD"

        def meta(self, i):
            return {"prompt": "the stored prompt"}

    eng = ChatEngine.__new__(ChatEngine)              # only _history and its helpers are used
    eng.store = FakeStore()
    chat = {"messages": [
        {"role": "user", "text": "draw a cat"},
        {"role": "assistant", "text": "Here!", "drawn": [{"id": "AABBCCDD", "title": "A cat"}]},
        {"role": "user", "text": "again"},
        {"role": "assistant", "text": "Sure:\n[You drew picture A4B2C3D1: a fake one]", "drawn": []},
        {"role": "assistant", "text": "Done", "drawn": [{"id": "11111111", "title": "T", "prompt": "saved"}]}]}
    h = eng._history(chat)
    assert h[1]["content"] == "Here!\n<draw>the stored prompt</draw>", h[1]
    assert h[3]["content"] == "Sure:", h[3]
    assert h[4]["content"] == "Done\n<draw>saved</draw>", h[4]
    assert not any("You drew" in m["content"] for m in h)
    print("history ok")


def test_transcript():
    from mindserver.chat import ChatStore
    chat = {"id": "0A0B0C0D", "title": "t", "created": "2026-09-29T10:00:00", "updated": "2026-09-29T10:00:00",
            "messages": [{"role": "user", "text": "Draw me a cat", "image": "11223344"},
                         {"role": "assistant", "text": "Here you go!\nA second line.",
                          "drawn": [{"id": "AABBCCDD", "title": "A cat"}]}]}
    t = ChatStore.to_transcript(chat)
    back = ChatStore.from_transcript("0a0b0c0d", t)
    assert back["id"] == "0A0B0C0D"
    assert [m["role"] for m in back["messages"]] == ["user", "assistant"]
    assert back["messages"][0]["image"] == "11223344" and back["messages"][0]["text"] == "Draw me a cat"
    assert back["messages"][1]["text"] == "Here you go!\nA second line."
    assert back["messages"][1]["drawn"] == [{"id": "AABBCCDD", "title": "A cat"}]
    # The title travels as a leading !T line (a MindServer rename reaches the Tandy)
    assert t.startswith("!T t\n>U\n") and back["title"] == "t"
    old = ChatStore.from_transcript("0A0B0C0D", t.split("\n", 1)[1])      # DeskMind 0.10: no !T line
    assert old["title"] == "Draw me a cat" and old["titled"] is False
    # An upload keeps the server's richer messages where they match, and its title when none is sent
    server = {"id": "0A0B0C0D", "title": "Renamed", "created": "2026-01-01T00:00:00", "updated": "x",
              "messages": [{"role": "user", "text": "Draw me a cat", "image": "11223344"},
                           {"role": "assistant", "text": "Here you go!\nA second line.",
                            "drawn": [{"id": "AABBCCDD", "title": "A cat", "prompt": "a cat, oil paint"}],
                            "tools": [{"name": "web_search", "args": {}, "summary": "s"}]}]}
    up = ChatStore.from_transcript("0A0B0C0D", t.split("\n", 1)[1] + ">U\nAnd a dog\n")
    merged = ChatStore.merge_upload(server, up)
    assert merged["title"] == "Renamed" and merged["created"] == "2026-01-01T00:00:00" and "titled" not in merged
    assert merged["messages"][1]["drawn"][0]["prompt"] == "a cat, oil paint" and merged["messages"][1]["tools"]
    assert merged["messages"][2] == {"role": "user", "text": "And a dog"}
    up = ChatStore.from_transcript("0A0B0C0D", "!T New name\n>U\nDraw me a dog\n")
    merged = ChatStore.merge_upload(server, up)
    assert merged["title"] == "New name" and merged["messages"] == [{"role": "user", "text": "Draw me a dog"}]
    print("transcript ok")


def test_music_splitter():
    from mindserver.text import DrawSplitter
    sp = DrawSplitter()
    vis = "".join(sp.feed(x) for x in ["Here is a tune! <mu", "sic>a fast cracktro", " tune</mus", "ic> and <draw>a cat</draw>."])
    vis += sp.finish()
    assert sp.music == ["a fast cracktro tune"] and sp.prompts == ["a cat"], (sp.music, sp.prompts)
    assert vis == "Here is a tune!  and .", repr(vis)
    print("music splitter ok")


def test_music_transcript():
    from mindserver.chat import ChatStore
    chat = {"id": "0A0B0C0D", "title": "t", "created": "2026-10-09T10:00:00", "updated": "2026-10-09T10:00:00",
            "messages": [{"role": "user", "text": "Make a song"},
                         {"role": "assistant", "text": "Coming up.", "music": [{"id": "12345678", "title": "Raster Rush"}],
                          "drawn": [{"id": "AABBCCDD", "title": "A cat"}]}]}
    back = ChatStore.from_transcript("0A0B0C0D", ChatStore.to_transcript(chat))
    assert back["messages"][1]["music"] == [{"id": "12345678", "title": "Raster Rush"}]
    assert back["messages"][1]["drawn"] == [{"id": "AABBCCDD", "title": "A cat"}]
    print("music transcript ok")


def test_music_spec_and_store():
    from mindserver.music import MusicStore, clean_spec, guess_style
    s = clean_spec({"style": "Dungeon", "key": "d minor", "tempo": "500", "energy": "LOW", "drums": "lots",
                    "length": "long", "title": "The \"Crypt\"", "extra": "dropped", "seed": "7"})
    assert s["style"] == "dungeon" and s["key"] == "D" and s["tempo"] == 200 and s["energy"] == "low"
    assert "drums" not in s and s["length"] == "long" and "extra" not in s and s["seed"] == 7, s
    assert clean_spec({"key": "Bb"})["key"] == "Bb" and clean_spec({"key": "f#"})["key"] == "F#"
    assert clean_spec({}, "a spooky cave theme")["style"] == "dungeon"
    assert guess_style("a happy village song") == "adventure" and guess_style("make it fast") == "cracktro"
    with tempfile.TemporaryDirectory() as d:
        st = MusicStore(d)
        a = st.add(b"T3P1aaaa", b"MThd", b"RIFF", {"title": "One", "report": {"seconds": 61.4}})
        b = st.add(b"T3P1bbbb", b"MThd", b"RIFF", {"title": "Two"})
        assert st.exists(a) and st.t3(a) == b"T3P1aaaa" and len(st.list()) == 2
        st.set_title(a, "Renamed song")
        assert st.meta(a)["title"] == "Renamed song"
        st.delete(b)
        assert not st.exists(b) and [m["id"] for m in st.list()] == [a]
        # Revisions: the new one keeps the project, the old one leaves the list (head false) but stays
        assert st.meta(a)["project"] == a and st.meta(a)["rev"] == 1 and st.arrangement(a) is None
        c = st.add(b"T3P1cccc", b"MThd", b"RIFF", {"title": "One", "project": a, "rev": 2, "parent": a},
                   {"voices": [[], [], []]})
        st.update(a, head=False)
        assert [m["id"] for m in st.list()] == [c] and len(st.list(heads_only=False)) == 2
        assert st.arrangement(c) == {"voices": [[], [], []]} and st.meta(c)["project"] == a
        st.delete(c)
        assert not os.path.exists(st.path(c, "arr.json"))
    assert guess_style("a slow blues please", ("cracktro", "blues")) == "blues"
    j = clean_spec({"style": "jazz", "length": "epic", "sketch": 1}, "", ("jazz",))
    assert j["style"] == "jazz" and j["length"] == "epic" and j["sketch"] is True, j
    assert clean_spec({"style": "jazz"}, "", ("cracktro",))["style"] == "cracktro"     # not offered: a guess
    print("music spec and store ok")


def test_workflows():
    from mindserver.comfy import ComfyClient, list_workflows
    ok, bad = list_workflows()
    assert "workflows/krea2_tandy.json" in ok and "workflows/krea2_fine_v5.json" in ok, (ok, bad)
    for name, lora in (("workflows/krea2_tandy.json", True), ("workflows/krea2_fine_v5.json", False)):
        c = ComfyClient(workflow=name)
        assert c.has_lora() == lora
        wf, seed = c.build("a red cube", seed=1234, steps=11, shortside=768, lora_on=False, lora_strength=0.5)
        r = c.roles
        assert seed == 1234
        assert wf[r["prompt"]]["inputs"]["text"] == "a red cube"
        assert wf[r["sampler"]]["inputs"]["seed"] == 1234 and wf[r["sampler"]]["inputs"]["steps"] == 11
        assert wf[r["save"]]["inputs"]["filename_prefix"] == "DeskMind/dm"
        size = wf[r["size"]]["inputs"]
        if "megapixels" in size:
            assert size["aspect_ratio"] == "4:3 (Standard)" and abs(size["megapixels"] - 0.786) < 0.001
        else:
            assert size["aspect"] == "4:3" and size["direction"] == "landscape" and size["shortside"] == 768
        if lora:
            assert wf[r["lora"]]["inputs"]["lora_1"] == {"on": False, "lora": "KNPV3_1.safetensors", "strength": 0.5}
        assert c.template[r["prompt"]]["inputs"]["text"] != "a red cube"     # template untouched
    assert ComfyClient(workflow="workflows/krea2_tandy.json").roles["prompt"] == "6"   # through the Rebalance node
    assert ComfyClient(workflow="workflows/krea2_fine_v5.json").roles["prompt"] == "104"
    for name, nid, default in (("workflows/krea2_tandy.json", "1", "krea2_turbo_fp8.safetensors"),
                               ("workflows/krea2_fine_v5.json", "106:1", "Krea 2 fineV5INT8FP8_v5BF16.safetensors")):
        c = ComfyClient(workflow=name)
        assert c.roles["unet"] == nid and c.default_unet() == default, (name, c.roles)
        wf, _ = c.build("x", seed=1)
        assert wf[nid]["inputs"]["unet_name"] == default                     # no override: the workflow's own
        wf, _ = c.build("x", seed=1, unet="Krea2_Turbo_fp8mixed.safetensors")
        assert wf[nid]["inputs"]["unet_name"] == "Krea2_Turbo_fp8mixed.safetensors"
        assert c.template[nid]["inputs"]["unet_name"] == default             # template untouched
    from mindserver.comfy import is_krea, list_unets
    assert is_krea("Krea 2 museByStableYogi_v35Int8Extended.safetensors") and not is_krea("flux1-krea-dev_fp8_scaled.safetensors")
    assert list_unets("http://127.0.0.1:9", timeout=0.5) is None              # nothing listening
    print("workflows ok")


def test_profiles():
    import json
    from mindserver.config import Config
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "settings.json")
        with open(path, "w", encoding="utf-8") as f:     # settings from before profiles
            json.dump({"comfy": {"workflow": "workflows/krea2_tandy.json", "steps": 9, "shortside": 640,
                                 "lora_on": False, "lora_strength": 0.7}}, f)
        cfg = Config(path)
        assert cfg.comfy_profile() == {"steps": 9, "shortside": 640, "lora_on": False, "lora_strength": 0.7}
        fine = cfg.comfy_profile("workflows/krea2_fine_v5.json")
        assert fine["steps"] == 12 and fine["shortside"] == 640
        cfg.set_comfy_profile("workflows/krea2_fine_v5.json", steps=10, bogus=1)
        cfg.data["comfy"]["workflow"] = "workflows/krea2_fine_v5.json"
        cfg.save()
        cfg2 = Config(path)
        assert cfg2.comfy_profile()["steps"] == 10 and "bogus" not in cfg2["comfy"]["profiles"]["workflows/krea2_fine_v5.json"]
        assert cfg2.comfy_profile("workflows/krea2_tandy.json")["steps"] == 9
        # Per-model profiles: a model inherits the workflow's values until it has its own.
        tandy, m = "workflows/krea2_tandy.json", "Krea2_Turbo_fp8mixed.safetensors"
        assert cfg2.comfy_model(tandy) == "" and cfg2.comfy_model() == ""
        assert cfg2.comfy_profile(tandy, m) == cfg2.comfy_profile(tandy)
        cfg2.set_comfy_profile(tandy, m, steps=6)
        cfg2.set_comfy_model(tandy, m)
        assert cfg2.comfy_profile(tandy)["steps"] == 6 and cfg2.comfy_profile(tandy)["shortside"] == 640
        assert cfg2.comfy_profile(tandy, "")["steps"] == 9                   # workflow default unchanged
        cfg2.save()
        cfg3 = Config(path)
        assert cfg3.comfy_model(tandy) == m and cfg3.comfy_profile(tandy)["steps"] == 6
        assert cfg3.comfy_model() == ""                                      # active workflow is fine_v5
        assert set(cfg3.comfy_profile(tandy)) == {"steps", "shortside", "lora_on", "lora_strength"}
    print("profiles ok")


def test_tool_history():
    from mindserver.chat import ChatEngine

    class FakeStore:
        def exists(self, i):
            return i == "AABBCCDD"

        def meta(self, i):
            return {"prompt": "the stored prompt"}

    eng = ChatEngine.__new__(ChatEngine)
    eng.store = FakeStore()
    chat = {"messages": [
        {"role": "user", "text": "draw a cat"},
        {"role": "assistant", "text": "Here!", "drawn": [{"id": "AABBCCDD", "title": "A cat"}]},  # synced: no prompt
        {"role": "user", "text": "who won?"},
        {"role": "assistant", "text": "Norris won.", "tools": [
            {"name": "web_search", "args": {"query": "f1"}, "summary": "1. Norris wins"}]},
        {"role": "user", "text": "song and picture"},
        {"role": "assistant", "text": "Sure:\n[You drew picture A4B2C3D1: a fake one]",
         "drawn": [{"id": "11111111", "title": "T", "prompt": "saved"}],
         "music": [{"id": "22222222", "title": "Tune", "request": "a fast tune"}]},
        {"role": "user", "text": "thanks"}]}
    h = eng._history(chat, tools=True)
    roles = [m["role"] for m in h]
    assert roles == ["user", "assistant", "tool", "user", "assistant", "tool", "assistant", "user",
                     "assistant", "tool", "tool", "user"], roles
    assert h[1]["content"] == "Here!" and h[1]["tool_calls"][0]["function"]["name"] == "draw_picture"
    assert '"the stored prompt"' in h[1]["tool_calls"][0]["function"]["arguments"]
    assert "AABBCCDD" not in h[2]["content"] and "A cat" in h[2]["content"]
    assert h[4]["content"] is None and h[5]["content"] == "1. Norris wins" and h[6]["content"] == "Norris won."
    assert h[8]["content"] == "Sure:" and [c["function"]["name"] for c in h[8]["tool_calls"]] == \
        ["draw_picture", "compose_music"]
    ids = [c["id"] for m in h for c in m.get("tool_calls", [])]
    assert len(ids) == len(set(ids)) == 4
    assert sorted(ids) == sorted(m["tool_call_id"] for m in h if m["role"] == "tool")
    assert not any("You drew" in str(m.get("content")) for m in h)
    assert eng._history(chat)[1]["content"] == "Here!\n<draw>the stored prompt</draw>"   # tags mode unchanged
    print("tool history ok")


def test_tool_reply():
    """The reply loop with a scripted Qwen: search round, draw after the reply, and the tags fallback."""
    from mindserver.chat import ChatEngine, ChatStore
    from mindserver.config import Config
    from mindserver.qwen import QwenError

    class FakeQwen:
        def __init__(self, script, reject=False):
            self.script, self.reject, self.requests = list(script), reject, []

        def stream(self, msgs, effort=None, max_tokens=None, tools=None):
            self.requests.append((list(msgs), tools))
            if tools and self.reject:
                raise QwenError("Qwen error 400: tools", 400)
            text, calls = self.script.pop(0)
            for k in range(0, len(text), 5):
                yield "content", text[k:k + 5]
            for c in calls:
                yield "tool_call", c
            yield "done", "tool_calls" if calls else "stop"

    class FakeSearch:
        def available(self):
            return True

        def search(self, q):
            return f"results for {q}"

        def read(self, u):
            return f"page {u}"

    with tempfile.TemporaryDirectory() as tmp:
        def engine(qwen):
            eng = ChatEngine.__new__(ChatEngine)
            eng.config, eng.store, eng.music = Config(os.path.join(tmp, "s.json")), None, None
            eng.chats, eng.qwen, eng.search = ChatStore(os.path.join(tmp, "chats")), qwen, FakeSearch()
            eng.drawn = []
            eng._draw = lambda chat, amsg, prompt, emit, enh, mode, extra=None: eng.drawn.append(prompt)
            eng.latent_available = lambda: False        # latentexplore may really be running on this PC
            return eng

        q = FakeQwen([("Let me check.", [{"id": "c1", "name": "web_search", "args": {"query": "f1 winner"}}]),
                      ("Norris won, says the BBC. Here's a car:",
                       [{"id": "c2", "name": "draw_picture", "args": {"prompt": "a  red car"}}])])
        eng, lines = engine(q), []
        chat = eng.reply(None, "who won? draw a car", None, lines.append)
        text = "".join(ln[2:] if ln.startswith("T ") else "\n" if ln == "N" else "" for ln in lines)
        assert "S searching f1 winner" in lines and lines[-1] == "D", lines
        assert "Let me check." in text and "Norris won" in text, text
        assert eng.drawn == ["a red car"], eng.drawn
        msgs, tools = q.requests[1]
        assert msgs[-2]["tool_calls"][0]["id"] == "c1" and msgs[-1] == \
            {"role": "tool", "tool_call_id": "c1", "content": "results for f1 winner"}
        assert {t["function"]["name"] for t in q.requests[0][1]} == {"draw_picture", "web_search", "read_page"}
        a = chat["messages"][-1]
        assert a["tools"][0]["summary"] == "results for f1 winner" and "Norris won" in a["text"]
        assert "web_search" in q.requests[0][0][0]["content"] and "<draw>" not in q.requests[0][0][0]["content"]

        # Search rounds are capped: the last request offers no search tools
        loop = [("", [{"id": f"s{i}", "name": "web_search", "args": {"query": f"q{i}"}}]) for i in range(3)]
        q = FakeQwen(loop + [("Gave up.", [])])
        eng = engine(q)
        eng.reply(None, "search forever", None, lambda ln: None)
        assert len(q.requests) == 4 and {t["function"]["name"] for t in q.requests[-1][1]} == {"draw_picture"}

        # NInfer rejects tools: the same reply is made with tags
        q = FakeQwen([("Here: <draw>a boat</draw>", [])], reject=True)
        eng, lines = engine(q), []
        chat = eng.reply(None, "draw a boat", None, lines.append)
        assert eng.drawn == ["a boat"] and q.requests[-1][1] is None
        assert "<draw>" in q.requests[-1][0][0]["content"]
        assert [m["role"] for m in chat["messages"]] == ["user", "assistant"], chat["messages"]

        # random_picture: offered only while latentexplore is up; latentexplore's prompt is drawn unenhanced
        import mindserver.chat as CH
        q = FakeQwen([("A surprise coming up!", [{"id": "r1", "name": "random_picture", "args": {"theme": "a  fox"}}])])
        eng, lines, got = engine(q), [], []
        eng.latent_available = lambda: True
        eng._draw = lambda chat, amsg, prompt, emit, enh, mode, extra=None: got.append((prompt, enh, extra))
        old = CH.random_prompt
        CH.random_prompt = lambda url, theme, timeout: (f"fixed {theme}", f"raw {theme}")
        try:
            eng.reply(None, "surprise me with a fox", None, lines.append)
        finally:
            CH.random_prompt = old
        assert {t["function"]["name"] for t in q.requests[0][1]} == {"draw_picture", "random_picture", "web_search", "read_page"}
        assert "random_picture" in q.requests[0][0][0]["content"]          # random_chat.txt is in the system prompt
        assert got == [("fixed a fox", False, {"tool": "random_picture", "random": "raw a fox", "theme": "a fox"})], got
        assert "S randomizing" in lines and lines[-1] == "D", lines

        # latentexplore fails: an E line, no drawing
        q = FakeQwen([("Here you go.", [{"id": "r2", "name": "random_picture", "args": {}}])])
        eng, lines = engine(q), []
        eng.latent_available = lambda: True

        def boom(url, theme, timeout):
            raise CH.LatentError("latentexplore is not reachable (ConnectError)")
        CH.random_prompt, old = boom, CH.random_prompt
        try:
            eng.reply(None, "random picture", None, lines.append)
        finally:
            CH.random_prompt = old
        assert eng.drawn == [] and any(ln.startswith("E Random picture failed") for ln in lines), lines
    print("tool reply ok")


def test_latent():
    """latent.random_prompt against a fake latentexplore: the requests match api.md's Random + Auto-fix recipe."""
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    from mindserver.latent import LatentError, random_prompt, template
    from mindserver.tools import replay

    seen = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((self.path, body))
            if self.path == "/api/prompt":
                out = {"seed": "1", "prompts": [body["template"].replace("{#suggestion}", "moon  , fog")]}
            elif body["prompt"].startswith("boom"):
                self.send_response(502)
                self.end_headers()
                self.wfile.write(b'{"error":"NInfer is not running"}')
                return
            else:
                out = {"text": "A fixed " + body["prompt"]}
            data = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"
    try:
        fixed, raw = random_prompt(url)
        assert raw == "moon , fog" and fixed == "A fixed moon , fog", (fixed, raw)
        p, b = seen[0]
        assert p == "/api/prompt" and b["template"] == "{#suggestion}" and b["count"] == 1
        assert b["settings"] == {"includeAdult": False, "mode": "Plain", "provider": "comfy-local",
                                 "providerParams": {"comfy-local": {"comfyWorkflow": "krea2"}},
                                 "autoAddFx": False, "autoAddArtists": False}
        assert seen[1] == ("/api/rewrite", {"providerId": "ninfer", "prompt": "moon , fog", "mode": "fix"})
        random_prompt(url, "a {red} fox,")
        assert seen[2][1]["template"] == "a red fox, {#suggestion}"
        assert "main subject of the picture must be a red fox" in seen[3][1]["system"]
        assert "system" not in seen[1][1]                                   # no theme: the built-in Auto-fix
        try:
            random_prompt(url, "boom")
            assert False, "502 must raise"
        except LatentError as e:
            assert "502" in str(e) and "NInfer is not running" in str(e)
    finally:
        srv.shutdown()
    try:
        random_prompt("http://127.0.0.1:9", timeout=1)
        assert False
    except LatentError as e:
        assert "not reachable" in str(e)
    assert template("") == "{#suggestion}"
    # History: a random picture is replayed as a random_picture call, not as draw_picture
    h = replay("Surprise!", [{"id": "A", "title": "Moon", "prompt": "p", "tool": "random_picture", "theme": "fox"}],
               [], [], lambda d: d["prompt"])
    assert h[0]["tool_calls"][0]["function"]["name"] == "random_picture"
    assert json.loads(h[0]["tool_calls"][0]["function"]["arguments"]) == {"theme": "fox"}
    print("latent ok")


def test_random_job_and_cancel():
    """Create > Random / Auto generation: a random job gets its prompt from latentexplore in the prepare
    step; cancel skips a queued job and interrupts ComfyUI for a running one."""
    import json
    import queue
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from types import SimpleNamespace

    from mindserver.chat import ChatEngine
    from mindserver.comfy import ComfyClient, ComfyError
    from mindserver.jobs import Job, JobQueue

    seen = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n)) if n else {}
            seen.append(self.path)
            if self.path == "/api/prompt":
                out = {"seed": "1", "prompts": ["a lantern in fog"]}
            elif self.path == "/api/rewrite":
                out = {"text": "A brass lantern glowing in thick fog at night"}
            elif self.path == "/prompt":
                out = {"prompt_id": "p1"}
            else:
                out = {}
            data = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            seen.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"
    try:
        # prepare step of a random job
        job = Job(1, "", "640", random=True)
        updates = []
        fake = SimpleNamespace(jobs=SimpleNamespace(_update=lambda j, **kw: updates.append(kw)),
                               config={"latent": {"url": url, "timeout": 5}})
        ChatEngine._prepare_job(fake, job)
        assert job.prompt == "A brass lantern glowing in thick fog at night", job.prompt
        assert job.original_prompt == "a lantern in fog" and job.title.startswith("A brass lantern"), job
        assert updates == [{"text": "inventing a random idea"}]

        # cancel: a queued job is marked at once and the worker skips it; a running one only gets the flag
        q = JobQueue.__new__(JobQueue)
        q.jobs, q._q, q._cond, q.listeners = {}, queue.Queue(), threading.Condition(), []
        a, b = Job(2, "x", "640"), Job(3, "y", "640", status="running")
        q.cancel(a)
        q.cancel(b)
        assert a.status == "error" and a.error == "Cancelled" and a.line() == "E Cancelled"
        assert b.cancelled and b.status == "running"
        done = Job(4, "z", "640", status="done", image_id="ABCD1234")
        q.cancel(done)
        assert not done.cancelled and done.status == "done"

        # ComfyClient.run stops a cancelled draw and interrupts ComfyUI
        c = ComfyClient.__new__(ComfyClient)
        c.url, c.client_id = url, "t"
        seen.clear()
        try:
            c.run({}, cancelled=lambda: True, timeout=5)
            assert False, "a cancelled run must raise"
        except ComfyError as e:
            assert str(e) == "Cancelled"
        assert "/prompt" in seen and "/interrupt" in seen, seen
    finally:
        srv.shutdown()
    print("random job + cancel ok")


def test_close_windows_match():
    """Shut down all closes only the launcher windows of our services, matched by the .bat path."""
    from mindserver.services import pick_windows
    bats = [r"H:\Ninfer Qwen\launch-ninfer.bat", r"H:\Dos Projects\X\run_comfy_image.bat"]
    rows = [(1, r'cmd  /c call "H:\Ninfer Qwen\launch-ninfer.bat"'),
            (2, r'cmd /c start "ComfyUI (4090)" cmd /c call "h:\dos projects\x\RUN_COMFY_IMAGE.BAT"'),
            (3, r'"C:\WINDOWS\system32\cmd.exe" /C "C:\Program Files\AMD\AMDRSServ.exe"'),
            (4, r'cmd /k cd /d "H:\Ninfer Qwen"'),                     # the user's own console there
            (5, None)]
    assert pick_windows(rows, bats) == [1, 2], pick_windows(rows, bats)
    print("close windows ok")


if __name__ == "__main__":
    test_tpi_roundtrip()
    test_pack_bits()
    test_cga_choose()
    test_tpi_cga()
    test_prompts_cga()
    test_store()
    test_tombstones()
    test_title()
    test_screen_shot()
    test_text_stream()
    test_old_draw_note()
    test_history()
    test_tool_history()
    test_tool_reply()
    test_latent()
    test_random_job_and_cancel()
    test_close_windows_match()
    test_transcript()
    test_music_splitter()
    test_music_transcript()
    test_music_spec_and_store()
    test_workflows()
    test_profiles()
    print("ALL OK")
