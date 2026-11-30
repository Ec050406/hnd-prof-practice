from picarx import Picarx
from time import sleep
import readchar

# ---- Tuning ----
SPEED = 80          # drive power (0-100)
STEER_ANGLE = 30    # steering angle; the library caps this at 30 anyway
INNER_RATIO = 0.2   # inner wheel speed as a fraction of the outer wheel
                    #   1.0 = no help, 0.5 = tighter, 0.0 = inner wheel stopped,
                    #   negative (e.g. -0.3) = inner wheel reverses (tightest)
SPIN_SPEED = 60     # power for spinning on the spot (q / e)
BURST = 0.5         # seconds each key press drives for

manual = '''
Press keys on keyboard to control PiCar-X!
    w: Forward
    a: Turn left (tight)
    s: Backward
    d: Turn right (tight)
    q: Spin left on the spot
    e: Spin right on the spot
    i: Head up
    k: Head down
    j: Turn head left
    l: Turn head right
    ctrl+c: Quit
'''


def show_info():
    print("\033[H\033[J", end='')  # clear terminal window
    print(manual)


def tight_turn(px, direction):
    """direction: -1 = left, +1 = right.

    Steers the wheels, then slows (or reverses) the inner wheel so the car
    pivots around it. Motor 2 is driven with a negative value for forward,
    the same convention Picarx.forward() uses.
    """
    angle = STEER_ANGLE * direction
    px.set_dir_servo_angle(angle)
    outer = SPEED
    inner = SPEED * INNER_RATIO
    if direction > 0:   # right turn: motor 1 is the inner wheel
        px.set_motor_speed(1, inner)
        px.set_motor_speed(2, -outer)
    else:               # left turn: motor 2 is the inner wheel
        px.set_motor_speed(1, outer)
        px.set_motor_speed(2, -inner)


def spin(px, direction):
    """Spin on the spot: wheels straight, the two motors run opposite ways."""
    px.set_dir_servo_angle(0)
    if direction > 0:   # spin right
        px.set_motor_speed(1, -SPIN_SPEED)
        px.set_motor_speed(2, -SPIN_SPEED)
    else:               # spin left
        px.set_motor_speed(1, SPIN_SPEED)
        px.set_motor_speed(2, SPIN_SPEED)


if __name__ == "__main__":
    px = None
    try:
        pan_angle = 0
        tilt_angle = 0
        px = Picarx()
        show_info()
        while True:
            key = readchar.readkey()
            key = key.lower()
            if key in ('wsadqeikjl'):
                if 'w' == key:
                    px.set_dir_servo_angle(0)
                    px.forward(SPEED)
                elif 's' == key:
                    px.set_dir_servo_angle(0)
                    px.backward(SPEED)
                elif 'a' == key:
                    tight_turn(px, -1)
                elif 'd' == key:
                    tight_turn(px, 1)
                elif 'q' == key:
                    spin(px, -1)
                elif 'e' == key:
                    spin(px, 1)
                elif 'i' == key:
                    tilt_angle = min(tilt_angle + 5, 35)
                elif 'k' == key:
                    tilt_angle = max(tilt_angle - 5, -35)
                elif 'l' == key:
                    pan_angle = min(pan_angle + 5, 35)
                elif 'j' == key:
                    pan_angle = max(pan_angle - 5, -35)

                px.set_cam_tilt_angle(tilt_angle)
                px.set_cam_pan_angle(pan_angle)
                show_info()
                sleep(BURST)
                px.stop()

            elif key == readchar.key.CTRL_C:
                print("\n Quit")
                break

    finally:
        if px is not None:
            px.set_cam_tilt_angle(0)
            px.set_cam_pan_angle(0)
            px.set_dir_servo_angle(0)
            px.stop()
            sleep(.2)