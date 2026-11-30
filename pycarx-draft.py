from picarx import Picarx
from time import sleep, time
import readchar

# ---- Tuning ----
SPEED = 2          # drive power (0-100)
STEER_ANGLE = 30    # steering angle; the library caps this at 30 anyway
INNER_RATIO = 0.2   # inner wheel speed as a fraction of the outer wheel
                    #   1.0 = no help, 0.5 = tighter, 0.0 = inner wheel stopped,
                    #   negative (e.g. -0.3) = inner wheel reverses (tightest)
SPIN_SPEED = 2     # power for spinning on the spot (q / e)
BURST = 0.2        # seconds each key press drives for

# ---- Wall protection (ultrasonic sensor) ----
STOP_DISTANCE = 10  # cm: won't drive forward if a wall is closer than this
CHECK_EVERY = 0.05  # seconds between distance checks while driving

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


def show_info(distance=None, message=""):
    print("\033[H\033[J", end='')  # clear terminal window
    print(manual)
    if distance is None:
        print("  Distance ahead: no reading")
    else:
        print("  Distance ahead: %.1f cm   (stops below %d cm)" % (distance, STOP_DISTANCE))
    if message:
        print("  " + message)


def read_distance(px):
    """Distance to the nearest object in cm, or None if there's no valid reading.

    The sensor returns a negative number when it times out (usually nothing in
    range), so that counts as 'no wall'.
    """
    d = px.ultrasonic.read()
    if d is None or d <= 0:
        return None
    return d


def wall_ahead(px):
    d = read_distance(px)
    return d is not None and d < STOP_DISTANCE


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


def run_burst(px, moving_forward):
    """Keep the current motion for BURST seconds, then stop.

    If the car is moving forward, keep checking the sensor and stop early
    as soon as a wall comes within STOP_DISTANCE. Returns a message if it
    had to stop for a wall.
    """
    end = time() + BURST
    while time() < end:
        if moving_forward and wall_ahead(px):
            px.stop()
            return "WALL AHEAD - stopped"
        sleep(CHECK_EVERY)
    px.stop()
    return ""


if __name__ == "__main__":
    px = None
    try:
        pan_angle = 0
        tilt_angle = 0
        px = Picarx()
        show_info(read_distance(px))
        while True:
            key = readchar.readkey()
            key = key.lower()
            if key in ('wsadqeikjl'):
                message = ""
                moving_forward = key in 'wad'

                # Refuse to start moving forward if a wall is already too close
                if moving_forward and wall_ahead(px):
                    px.stop()
                    message = "WALL AHEAD - forward blocked, reverse (s) or spin (q/e)"
                    show_info(read_distance(px), message)
                    continue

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

                if key in 'wsadqe':
                    message = run_burst(px, moving_forward)
                show_info(read_distance(px), message)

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