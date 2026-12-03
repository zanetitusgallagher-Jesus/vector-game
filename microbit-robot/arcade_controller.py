# ARCADE ROBOT CONTROLLER - MakeCode Arcade Python
# Extension needed: radio  (Extensions -> search "radio")
# D-pad = drive (diagonals = smooth curves, left/right alone = spin)
# Hold A = TURBO, B = HORN, MENU = change speed level

speeds = [100, 100, 100]   # max power always
level = 2
cmd = "STOP"
turbo = False
radio.set_group(1)
radio.set_transmit_power(7)

bg = image.create(160, 120)
scene.set_background_image(bg)

def current_speed():
    if turbo:
        return 100
    return speeds[level]

def send_speed():
    radio.send_string("SPD:" + str(current_speed()))

def on_a_down():
    global turbo
    turbo = True
    send_speed()
controller.A.on_event(ControllerButtonEvent.PRESSED, on_a_down)

def on_a_up():
    global turbo
    turbo = False
    send_speed()
controller.A.on_event(ControllerButtonEvent.RELEASED, on_a_up)

def on_b():
    radio.send_string("HORN")
controller.B.on_event(ControllerButtonEvent.PRESSED, on_b)

def on_menu():
    global level
    level = (level + 1) % len(speeds)
    send_speed()
controller.menu.on_event(ControllerButtonEvent.PRESSED, on_menu)

def read_dpad():
    up = controller.up.is_pressed()
    down = controller.down.is_pressed()
    left = controller.left.is_pressed()
    right = controller.right.is_pressed()
    if up and left:
        return "FL"
    if up and right:
        return "FR"
    if down and left:
        return "BL"
    if down and right:
        return "BR"
    if up:
        return "FWD"
    if down:
        return "BWD"
    if left:
        return "SL"
    if right:
        return "SR"
    return "STOP"

def draw():
    bg.fill(15)
    bg.print("ROBOT CONTROLLER", 32, 4, 5)
    bg.print("A:TURBO B:HORN MENU:SPD", 11, 16, 11)
    # robot body + wheels
    bg.fill_rect(68, 42, 24, 28, 12)
    bg.fill_rect(63, 46, 5, 20, 1)
    bg.fill_rect(92, 46, 5, 20, 1)
    # direction marker
    dx = 0
    dy = 0
    if cmd == "FWD" or cmd == "FL" or cmd == "FR":
        dy = -1
    if cmd == "BWD" or cmd == "BL" or cmd == "BR":
        dy = 1
    if cmd == "FL" or cmd == "BL" or cmd == "SL":
        dx = -1
    if cmd == "FR" or cmd == "BR" or cmd == "SR":
        dx = 1
    color = 7
    if cmd == "STOP":
        color = 2
    bg.fill_rect(77 + dx * 26, 53 + dy * 24, 6, 6, color)
    bg.print("CMD: " + cmd, 4, 92, 1)
    bg.print("LVL " + str(level + 1), 120, 92, 1)
    # speed bar
    bar_color = 9
    if turbo:
        bar_color = 4
        bg.print("TURBO!", 110, 104, 4)
    bg.draw_rect(4, 104, 102, 9, 1)
    bg.fill_rect(5, 105, current_speed(), 7, bar_color)

def on_update():
    global cmd
    cmd = read_dpad()
    radio.send_string(cmd)   # resent 10x per second so nothing is missed
    radio.send_string("HB")  # heartbeat: robot auto-stops if this goes quiet
    draw()
game.on_update_interval(100, on_update)

send_speed()
