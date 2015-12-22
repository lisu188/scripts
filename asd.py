import ctypes
import random

SetCursorPos = ctypes.windll.user32.SetCursorPos

while True:
    SetCursorPos(random.randint(0, 500), random.randint(0, 500))
