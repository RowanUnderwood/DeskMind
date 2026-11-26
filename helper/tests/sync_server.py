"""A private MindServer for the DeskMind sync test in 86Box (vm\\dm_sl2, DESKMIND.CFG port 8291).

    .venv\\Scripts\\python -m tests.sync_server [--port 8291] [--check]

Its pictures, chats and songs live in a temporary folder (out\\sync_test\\), seeded against the VM's
test files (vm\\files\\DMTEST): something to download, something deleted on the server, something only
on the Tandy, a chat renamed on the server.  The real data (helper\\data) is only read, for copies.
--check prints what the server has after the VM ran its syncs (run it with the server stopped).
"""

import argparse
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mindserver.chat import ChatStore  # noqa: E402
from mindserver.config import DATA_DIR, HELPER_DIR, Config  # noqa: E402
from mindserver.music import MusicStore  # noqa: E402
from mindserver.store import Store  # noqa: E402

ROOT = os.path.join(HELPER_DIR, "out", "sync_test")
REAL = Store(os.path.join(DATA_DIR, "images"))
VM_CHATS = os.path.join(HELPER_DIR, "..", "vm", "files", "DMTEST", "CHATS")

ON_SERVER = ["6DCF177E", "FA08A43C"]                 # here and on the Tandy: left alone
TOMBSTONED = ["8B054FD2"]                            # deleted on the server: the Tandy deletes it
SERVER_ONLY = ["09B5ED1B", "0A5EE64D"]               # the Tandy downloads these
# 76F9C01E, F30B4907, FB200927: only on the Tandy -> the test uploads them
SONG_GONE = "DEADBEEF"                               # a song on the Tandy, deleted on the server


def stores():
    return (Store(os.path.join(ROOT, "images")), ChatStore(os.path.join(ROOT, "chats")),
            MusicStore(os.path.join(ROOT, "music")))


def seed():
    shutil.rmtree(ROOT, ignore_errors=True)
    img, chats, music = stores()
    for id_ in ON_SERVER + SERVER_ONLY:
        for ext in ("png", "json", "640.tpi"):
            src = REAL.path(id_, ext)
            if os.path.exists(src):
                shutil.copy(src, img.path(id_, ext))
    for id_ in TOMBSTONED:
        img.deleted.add(id_)
    # Chats: the Tandy's 6C78EBE5 renamed here; a new chat; a chat the Tandy has that was deleted here
    with open(os.path.join(VM_CHATS, "6C78EBE5.TCH"), encoding="cp437") as f:
        c = chats.from_transcript("6C78EBE5", f.read())
    c.pop("titled", None)
    c["title"] = "Renamed on the server"
    chats.save(c)
    new = chats.new("A chat made on the PC")
    new["id"] = "C0FFEE01"
    new["messages"] = [{"role": "user", "text": "A chat made on the PC"},
                       {"role": "assistant", "text": "It should appear on the Tandy after Chat > Sync."}]
    chats.save(new)
    chats.deleted.add("2222BBBB")
    # Songs: one to download, one deleted
    real_music = MusicStore(os.path.join(DATA_DIR, "music"))
    head = real_music.list()[0]
    for ext in ("t3", "json"):
        shutil.copy(real_music.path(head["id"], ext), music.path(head["id"], ext))
    music.deleted.add(SONG_GONE)
    print("seeded", ROOT, "| song to download:", head["id"], head.get("title"))


def check():
    img, chats, music = stores()
    print("pictures:", sorted(m["id"] for m in img.list()))
    print("chats:", [(c["id"], c["title"], c["count"]) for c in chats.list()])
    print("songs:", [m["id"] for m in music.list()])
    print("deleted img/chat/music:", img.deleted.ids(), chats.deleted.ids(), music.deleted.ids())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8291)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        check()
        return
    seed()
    import logging
    logging.basicConfig(level=logging.INFO, filename=os.path.join(ROOT, "server.log"),
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    from mindserver.server import MindServer
    cfg = Config()
    cfg.path = os.path.join(HELPER_DIR, "out", "settings_test.json")
    cfg.data["server"]["port"] = a.port
    srv = MindServer(cfg)
    img, chats, music = stores()
    srv.store = srv.jobs.store = srv.chat.store = img
    srv.chat.chats = chats
    srv.music.store = music
    srv.start()
    print(f"sync test server on port {a.port}; Ctrl+C stops it")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        srv.stop()


if __name__ == "__main__":
    main()
