"""When the launcher listens to the controller. Dear ImGui's GLFW backend polls every pad whatever window is in front, so
without this the pad that plays the game also walks the launcher behind it and flips its settings (GitHub issue #3).

The pad counts only while the launcher is the foreground window and no game started from it is running. It comes back
GRACE_S after both hold again: the A press that quit the game must not press the focused Play button."""
import os
import sys
import time

GRACE_S = 0.6


def window_in_front():
    """True while a window of this process is the foreground window. Not GLFW's own focused flag: on Windows that is the
    thread's active window, which stays set when the window never became (or is no longer) the foreground one.
    Elsewhere there is no such question to ask without a dependency; the running-game rule covers the normal case."""
    if sys.platform != "win32":
        return True
    import ctypes
    from ctypes import wintypes as wt
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wt.HWND
    u.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
    hwnd = u.GetForegroundWindow()
    if not hwnd:                        # the desktop is switching windows, or locked
        return False
    pid = wt.DWORD(0)
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value == os.getpid()


class PadGate:
    def __init__(self, in_front=window_in_front, clock=time.monotonic):
        self._in_front = in_front
        self._clock = clock
        self._since = None              # when both conditions last became true
        self.open = False

    def update(self, game_running):
        """Once per frame, before Dear ImGui's new frame. Returns True while the pad may drive the launcher."""
        if game_running or not self._in_front():
            self._since = None
            self.open = False
        else:
            now = self._clock()
            if self._since is None:
                self._since = now
            self.open = now - self._since >= GRACE_S
        return self.open

    def apply(self, game_running):
        """update() + Dear ImGui: without the gamepad flag the backend does not read the pad at all. Keys still held at
        the moment it closes are let go, or they would stay down until the pad is read again."""
        from imgui_bundle import imgui
        was = self.open
        io = imgui.get_io()
        flag = imgui.ConfigFlags_.nav_enable_gamepad
        if self.update(game_running):
            io.config_flags |= flag
        else:
            io.config_flags &= ~flag
            if was:
                io.clear_input_keys()
