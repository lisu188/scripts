import ctypes
import time
import random
import math

def move_mouse(x, y):
    ctypes.windll.user32.SetCursorPos(x, y)

def get_screen_size():
    user32 = ctypes.windll.user32
    user32.SetProcessDPIAware()
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)

def smooth_move_mouse(x1, y1, x2, y2, steps=50, duration=1):
    """
    Smoothly move the mouse from (x1, y1) to (x2, y2) in a curved path.
    """
    for t in range(steps + 1):
        t_ratio = t / steps
        # Curve: Quadratic Bezier Path
        mid_x = (x1 + x2) // 2 + random.randint(-100, 100)
        mid_y = (y1 + y2) // 2 + random.randint(-100, 100)

        bezier_x = (1 - t_ratio) ** 2 * x1 + 2 * (1 - t_ratio) * t_ratio * mid_x + t_ratio ** 2 * x2
        bezier_y = (1 - t_ratio) ** 2 * y1 + 2 * (1 - t_ratio) * t_ratio * mid_y + t_ratio ** 2 * y2

        move_mouse(int(bezier_x), int(bezier_y))
        time.sleep(duration / steps)

# Get the screen dimensions
screen_width, screen_height = get_screen_size()

while True:
    # Random start and end points on the screen
    start_x = random.randint(0, screen_width)
    start_y = random.randint(0, screen_height)
    end_x = random.randint(0, screen_width)
    end_y = random.randint(0, screen_height)

    # Smoothly move mouse in a curved path
    smooth_move_mouse(start_x, start_y, end_x, end_y, steps=random.randint(50, 100), duration=random.uniform(1, 3))

    # Random sleep time
    time.sleep(random.uniform(3, 7))
