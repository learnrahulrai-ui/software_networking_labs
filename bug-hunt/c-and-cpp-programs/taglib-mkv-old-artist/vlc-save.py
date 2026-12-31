# what VLC's "Tools, Media information, Save metadata" does, through libvlc. usage: vlcsave.py FILE [ARTIST GENRE]
import ctypes as C, sys, time
L = C.CDLL("libvlc.so.5"); L.libvlc_new.restype = C.c_void_p; L.libvlc_media_new_path.restype = C.c_void_p; L.libvlc_media_new_path.argtypes = [C.c_void_p, C.c_char_p]
L.libvlc_media_get_meta.restype = C.c_char_p; L.libvlc_media_get_meta.argtypes = [C.c_void_p, C.c_int]; L.libvlc_media_set_meta.argtypes = [C.c_void_p, C.c_int, C.c_char_p]
L.libvlc_media_save_meta.argtypes = [C.c_void_p]; L.libvlc_media_parse_with_options.argtypes = [C.c_void_p, C.c_int, C.c_int]; L.libvlc_media_get_parsed_status.argtypes = [C.c_void_p]
A = (C.c_char_p * 1)(b"--quiet"); i = L.libvlc_new(1, A)
def open_(f):
    m = L.libvlc_media_new_path(i, f.encode()); L.libvlc_media_parse_with_options(m, 0, 5000)
    for _ in range(60):
        if L.libvlc_media_get_parsed_status(m): break
        time.sleep(.1)
    return m
def show(m, t): print(f"{t:14}", {n: (L.libvlc_media_get_meta(m, k) or b"").decode() for n, k in [("title", 0), ("artist", 1), ("genre", 2), ("album", 4), ("description", 6), ("date", 8)]})
f = sys.argv[1]; m = open_(f); show(m, "VLC reads")
if len(sys.argv) > 2:
    L.libvlc_media_set_meta(m, 1, sys.argv[2].encode()); L.libvlc_media_set_meta(m, 2, sys.argv[3].encode()); show(m, "you type"); print("save", L.libvlc_media_save_meta(m)); show(open_(f), "opened again")
