
class PushUpCounter:

    def __init__(
        self,
        down_threshold=100,
        up_threshold=160,
        max_body_orientation=30,
        min_hip_angle=150,
        max_hip_angle=180
    ):

        # Elbow angle thresholds
        self.down_threshold = down_threshold
        self.up_threshold = up_threshold

        # Body position thresholds
        self.max_body_orientation = max_body_orientation
        self.min_hip_angle = min_hip_angle
        self.max_hip_angle = max_hip_angle

        # Initial state
        self.state = "WAITING"

        # Repetition count
        self.count = 0

    def update(self, elbow_angle, hip_angle, body_orientation):

        # Check whether the person is in a valid push-up position
        valid_position = (
            elbow_angle is not None
            and hip_angle is not None
            and body_orientation is not None
            and body_orientation <= self.max_body_orientation
            and self.min_hip_angle <= hip_angle <= self.max_hip_angle
        )

        # Do not count movements outside a valid push-up position
        if not valid_position:
            self.state = "WAITING"
            return self.count, self.state

        # Detect starting UP position
        if self.state == "WAITING":

            if elbow_angle >= self.up_threshold:
                self.state = "UP"

        # Detect lowering movement
        elif self.state == "UP":

            if elbow_angle <= self.down_threshold:
                self.state = "DOWN"

        # Detect return to UP position
        elif self.state == "DOWN":

            if elbow_angle >= self.up_threshold:
                self.state = "UP"
                self.count += 1

        return self.count, self.state

    def reset(self):

        self.count = 0
        self.state = "WAITING"


# Independent counter test
if __name__ == "__main__":

    counter = PushUpCounter()

    print("FitVision AI - Push-Up Counter Test")
    print("-----------------------------------")

    # Each test contains:
    # elbow angle, hip angle, body orientation

    test_data = [

        # Standing: should not count
        (170, None, 88),

        # Bent forward: should not count
        (60, 170, 76),

        # Push-up starting position
        (170, 176, 15),

        # Push-up bottom position
        (60, 170, 1),

        # Return to starting position: count 1
        (170, 176, 15),

        # Another push-up bottom position
        (60, 170, 1),

        # Return again: count 2
        (170, 175, 15),

    ]

    for elbow, hip, orientation in test_data:

        count, state = counter.update(
            elbow,
            hip,
            orientation
        )

        print(
            f"Elbow: {elbow} | "
            f"Hip: {hip} | "
            f"Orientation: {orientation} | "
            f"State: {state} | "
            f"Reps: {count}"
        )

    print("-----------------------------------")
    print(f"Final Repetition Count: {counter.count}")
