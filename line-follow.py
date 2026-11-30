from picarx import Picarx
from time import sleep, time

# ---- Tuning ----
POWER = 10            # drive power; keep low so the car can react in time
OFFSET = 20           # steering angle used to correct back onto the line
GAP_TIME = 0.2        # s: keep going if the line vanishes briefly (small gaps, bumps)
RECOVER_POWER = 10    # power while reversing to find a lost line
RECOVER_TIME = 1.0    # s: how long to search before deciding the line has ended
RECOVER_ANGLE = 30    # steering angle while reversing to search
STOP_DISTANCE = 5    # cm: stop if something is in front of the car (0 to disable)
LOOP_DELAY = 0.01     # s between sensor readings

# ---- Calibration ----
CALIBRATE = True      # set False to skip and use the saved/default reference
SWEEP_POWER = 30      # power used to swivel the car during calibration
SWEEP_TIME = 0.4      # s to swivel each way (raise if sensors don't cross the line)
MIN_CONTRAST = 100    # minimum difference between line and floor readings

px = Picarx()
# If the car loses the line on your floor, run the grayscale calibration first,
# or set the reference values by hand, e.g.:
# px.set_line_reference([1400, 1400, 1400])


def get_status():
    """Read the 3 grayscale sensors and return where the line is.

    get_line_status() gives one value per sensor; 1 means that sensor sees the
    line. This follows the mapping in SunFounder's own line-tracking example.
    If the car steers AWAY from the line, swap 'left' and 'right' below.
    """
    vals = px.get_grayscale_data()
    state = px.get_line_status(vals)
    if state[1] == 1:
        return 'forward'
    elif state[0] == 1:
        return 'left'
    elif state[2] == 1:
        return 'right'
    return 'none'


def spin(direction, power):
    """Swivel on the spot: -1 = left, +1 = right, 0 = stop."""
    px.set_dir_servo_angle(0)
    if direction == 0:
        px.stop()
    elif direction > 0:
        px.set_motor_speed(1, -power)
        px.set_motor_speed(2, -power)
    else:
        px.set_motor_speed(1, power)
        px.set_motor_speed(2, power)


def calibrate():
    """Swivel left and right over the line so every sensor sees both the line
    and the floor, then set each sensor's threshold halfway between the two.

    Returns True if calibration worked, False if the readings were too similar
    (the sensors probably didn't cross the line)."""
    input("Place the car with the middle sensor over the line, then press Enter to calibrate...")
    print("Calibrating...")

    lows = [float('inf')] * 3
    highs = [float('-inf')] * 3

    def sample(duration):
        end = time() + duration
        while time() < end:
            for i, v in enumerate(px.get_grayscale_data()):
                lows[i] = min(lows[i], v)
                highs[i] = max(highs[i], v)
            sleep(0.005)

    # left, right twice as far, then back left: ends up roughly where it started
    sample(0.1)
    spin(-1, SWEEP_POWER); sample(SWEEP_TIME)
    spin(1, SWEEP_POWER);  sample(SWEEP_TIME * 2)
    spin(-1, SWEEP_POWER); sample(SWEEP_TIME)
    spin(0, 0)
    sleep(0.2)

    print("  line (dark):  %s" % [round(v) for v in lows])
    print("  floor (light): %s" % [round(v) for v in highs])

    if any(h - l < MIN_CONTRAST for l, h in zip(lows, highs)):
        print("  Calibration failed: a sensor didn't see both the line and the floor.")
        print("  Check the car is centred on the line, or raise SWEEP_TIME.")
        return False

    reference = [round((l + h) / 2) for l, h in zip(lows, highs)]
    px.set_line_reference(reference)
    print("  Line reference set to %s" % reference)
    return True


def find_line_center():
    """After calibration, swivel gently until the middle sensor is on the line."""
    if get_status() == 'forward':
        return True
    for direction, t in ((-1, 0.3), (1, 0.6), (-1, 0.3)):
        spin(direction, SWEEP_POWER)
        end = time() + t
        while time() < end:
            if get_status() == 'forward':
                spin(0, 0)
                return True
            sleep(0.005)
    spin(0, 0)
    return get_status() != 'none'


def obstacle_ahead():
    if STOP_DISTANCE <= 0:
        return False
    d = px.ultrasonic.read()
    return d is not None and 0 < d < STOP_DISTANCE


def drive(status):
    if status == 'forward':
        px.set_dir_servo_angle(0)
    elif status == 'left':
        px.set_dir_servo_angle(-OFFSET)
    elif status == 'right':
        px.set_dir_servo_angle(OFFSET)
    px.forward(POWER)


def recover(last_status):
    """Back up, steering away from the side the line was last seen on, so the
    sensors swing back over it. Returns the new status if the line is found
    within RECOVER_TIME, otherwise None (the line has ended)."""
    if last_status == 'left':
        px.set_dir_servo_angle(RECOVER_ANGLE)
    elif last_status == 'right':
        px.set_dir_servo_angle(-RECOVER_ANGLE)
    else:
        px.set_dir_servo_angle(0)
    px.backward(RECOVER_POWER)

    end = time() + RECOVER_TIME
    while time() < end:
        status = get_status()
        if status != 'none':
            px.stop()
            return status
        sleep(LOOP_DELAY)
    px.stop()
    return None


def main():
    if CALIBRATE:
        if not calibrate():
            return
        find_line_center()
        sleep(0.5)

    # Make sure we start on the line
    if get_status() == 'none':
        print("No line under the car. Place the middle sensor over the line and run again.")
        return

    print("Following the line... (Ctrl+C to stop)")
    last_status = 'forward'
    lost_since = None

    while True:
        if obstacle_ahead():
            px.stop()
            print("Obstacle ahead - stopped.")
            return

        status = get_status()

        if status != 'none':
            lost_since = None
            last_status = status
            drive(status)
        else:
            if lost_since is None:
                lost_since = time()
            if time() - lost_since < GAP_TIME:
                # Brief gap: keep doing what we were doing
                pass
            else:
                found = recover(last_status)
                if found is None:
                    print("Line finished - stopped.")
                    return
                lost_since = None
                last_status = found
                drive(found)

        sleep(LOOP_DELAY)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        px.stop()
        px.set_dir_servo_angle(0)
        sleep(0.1)