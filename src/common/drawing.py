# Skeleton and landmark drawing
"""OpenCV rendering for the bicep curl application."""
import cv2

CONNECTIONS = ((11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24))

def draw_pose(frame, landmarks, threshold=0.55):
    h,w = frame.shape[:2]
    points = {}
    for i,lm in enumerate(landmarks):
        if float(getattr(lm,"visibility",0.0) or 0.0) >= threshold:
            points[i] = (int(lm.x*w), int(lm.y*h))
    for a,b in CONNECTIONS:
        if a in points and b in points:
            cv2.line(frame, points[a], points[b], (60,220,80), 2)
    for point in points.values():
        cv2.circle(frame, point, 5, (0,210,255), -1)

def draw_panel(frame, arm, angle, reps, feedback, score, panel_width=320):
    h,w = frame.shape[:2]
    left = max(0,w-panel_width)
    overlay = frame.copy()
    cv2.rectangle(overlay,(left,0),(w,h),(25,29,38),-1)
    cv2.addWeighted(overlay,0.90,frame,0.10,0,frame)
    angle_text = f"{angle:.1f} deg" if angle is not None else "--"
    score_text = f"{score:.1f}/100" if score is not None else "--"
    rows = [
        ("FITVISION AI",(245,245,245),0.7),("BICEP CURL",(170,190,220),0.55),
        (f"Arm: {arm}",(235,235,235),0.55),(f"Elbow: {angle_text}",(0,220,255),0.52),
        (f"Repetitions: {reps}",(80,240,110),0.65),
        (f"Last score: {score_text}",(235,235,235),0.5),
        ("Feedback",(170,190,220),0.55),(feedback,(0,220,255),0.46),
        ("Press Q to finish",(180,180,180),0.45)
    ]
    y=45
    for text,color,scale in rows:
        cv2.putText(frame,text,(left+15,y),cv2.FONT_HERSHEY_SIMPLEX,scale,color,2,cv2.LINE_AA)
        y += 48 if text in ("FITVISION AI","Feedback") else 38
