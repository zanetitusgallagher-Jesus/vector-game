# ROBOT (WuKong board) - MakeCode micro:bit Python
# Extensions needed: wuKong (github.com/elecfreaks/pxt-wukong), radio
# Works with old controller (FWD/BWD/LEFT/RIGHT/STOP) and the Arcade controller

speed = 100   # always max power
last_cmd = "STOP"
last_heard = 0
failsafe = False

def drive(left: number, right: number):
    # S0 = left wheel (mirrored), S1 = right wheel
    wuKong.set_servo_speed(wuKong.ServoList.S0, -left)
    wuKong.set_servo_speed(wuKong.ServoList.S1, right)

def run(cmd: str):
    global last_cmd
    last_cmd = cmd
    half = Math.idiv(speed, 2)
    if cmd == "FWD":
        drive(speed, speed)
        basic.show_arrow(ArrowNames.NORTH)
    elif cmd == "BWD":
        drive(-speed, -speed)
        basic.show_arrow(ArrowNames.SOUTH)
    elif cmd == "LEFT":
        drive(speed, 0)
        basic.show_arrow(ArrowNames.WEST)
    elif cmd == "RIGHT":
        drive(0, speed)
        basic.show_arrow(ArrowNames.EAST)
    elif cmd == "FL":
        drive(speed, half)
        basic.show_arrow(ArrowNames.NORTH_WEST)
    elif cmd == "FR":
        drive(half, speed)
        basic.show_arrow(ArrowNames.NORTH_EAST)
    elif cmd == "BL":
        drive(-speed, -half)
        basic.show_arrow(ArrowNames.SOUTH_WEST)
    elif cmd == "BR":
        drive(-half, -speed)
        basic.show_arrow(ArrowNames.SOUTH_EAST)
    elif cmd == "SL":
        drive(speed, -speed)
        basic.show_arrow(ArrowNames.WEST)
    elif cmd == "SR":
        drive(-speed, speed)
        basic.show_arrow(ArrowNames.EAST)
    else:
        last_cmd = "STOP"
        drive(0, 0)
        basic.show_icon(IconNames.SQUARE)

def on_received_string(s):
    global speed, last_heard, failsafe
    last_heard = control.millis()
    if s == "HB":
        failsafe = True
        return
    if s == "HORN":
        music.play(music.tone_playable(Note.A4, music.beat(BeatFraction.QUARTER)),
            music.PlaybackMode.IN_BACKGROUND)
        return
    if s.substr(0, 4) == "SPD:":
        speed = 100   # ignore speed requests: always max power
        if last_cmd != "STOP":
            run(last_cmd)
        return
    if s != last_cmd:
        run(s)
radio.on_received_string(on_received_string)

def on_a():
    radio.send_string("FWD")
input.on_button_pressed(Button.A, on_a)
def on_b():
    radio.send_string("BWD")
input.on_button_pressed(Button.B, on_b)
def on_ab():
    radio.send_string("STOP")
    run("STOP")
input.on_button_pressed(Button.AB, on_ab)
def on_logo():
    run("STOP")
input.on_logo_event(TouchButtonEvent.PRESSED, on_logo)

radio.set_group(1)
radio.set_transmit_power(7)
wuKong.set_light_mode(wuKong.LightMode.BREATH)
run("STOP")
music.play(music.tone_playable(Note.C5, music.beat(BeatFraction.EIGHTH)),
    music.PlaybackMode.IN_BACKGROUND)

def on_forever():
    if failsafe and last_cmd != "STOP" and control.millis() - last_heard > 700:
        run("STOP")
    basic.pause(50)
basic.forever(on_forever)
