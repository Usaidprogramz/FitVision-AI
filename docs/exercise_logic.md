# Current exercise logic

| Mode | Counted movement | What interrupts an attempt |
| --- | --- | --- |
| Curl | Visible arm starts extended, bends past its curl threshold, and extends again. | Losing the arm or switching sides cancels the pending rep. |
| Push-up | A valid side-view plank moves from the upper elbow threshold through the lower threshold and back up. | Missing landmarks, side change, or exceeding the body-orientation/hip checks. |
| Squat | The calibrated leg goes from standing through the bottom and target-depth region, then returns upright. | Losing the calibrated leg. Press **R** to recalibrate (existing reps stay counted). |

The system uses image-plane joint angles as proxies. It does not assess
exercise safety or automatically decide which exercise the person is doing.
