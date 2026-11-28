"""Webcam capture and MediaPipe hand tracking."""

import cv2
import mediapipe as mp
import time
import threading


class CameraTracker:
    def __init__(self, camera_index=0, width=640, height=480):
        self.capture = cv2.VideoCapture(camera_index)
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.hands = mp.solutions.hands.Hands(
            static_image_mode=False, max_num_hands=1, model_complexity=0,
            min_detection_confidence=0.45, min_tracking_confidence=0.45,
        )
        self.drawer = mp.solutions.drawing_utils
        self.connections = mp.solutions.hands.HAND_CONNECTIONS
        self.last_frame = None
        self.last_landmarks = None
        self.gesture = "NO HAND"
        self.camera_error = None
        self._tip = None
        self._last_good_tip = None
        self._lock = threading.Lock()
        self._running = True
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    @property
    def is_open(self):
        return self.capture.isOpened()

    def _worker(self):
        while self._running:
            ok, frame = self.capture.read()
            if not ok:
                with self._lock:
                    self.last_frame = None
                    self.last_landmarks = None
                    self.gesture = "CAMERA UNAVAILABLE"
                    self.camera_error = "Camera opened but frame capture failed"
                time.sleep(0.05)
                continue
            frame = cv2.flip(frame, 1)
            try:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False
                result = self.hands.process(rgb)
                landmarks = result.multi_hand_landmarks[0] if result.multi_hand_landmarks else None
                if landmarks is not None:
                    point = landmarks.landmark[8]
                    h, w = frame.shape[:2]
                    tip = (point.x, point.y, w, h)
                else:
                    tip = None
                error = None
            except Exception as exc:
                landmarks, tip = None, None
                error = f"Hand tracking error: {exc}"
            with self._lock:
                self.last_frame = frame
                self.last_landmarks = landmarks
                self.gesture = self._classify(landmarks)
                self._tip = tip
                self.camera_error = error

    def update(self, game_size=(1000, 700)):
        with self._lock:
            tip = self._tip
            previous = self._last_good_tip
            if tip is not None:
                # Mild smoothing damps landmark jitter without adding much lag.
                if previous is not None:
                    alpha = 0.72
                    tip = (previous[0] * (1 - alpha) + tip[0] * alpha,
                           previous[1] * (1 - alpha) + tip[1] * alpha,
                           tip[2], tip[3])
                self._last_good_tip = tip
            else:
                self._last_good_tip = None
        if tip is None:
            return None
        width, height = game_size
        x_norm, y_norm, frame_width, frame_height = tip
        # The camera feed is stretched to the game surface in the preview.
        return (max(0, min(width - 1, int(x_norm * width))),
                max(0, min(height - 1, int(y_norm * height))))

    @staticmethod
    def _classify(hand):
        if hand is None:
            return "NO HAND"
        points = hand.landmark
        # Compare each fingertip with its PIP joint. Thumb is omitted because
        # its extension depends more strongly on hand orientation.
        extended = sum(points[tip].y < points[pip].y for tip, pip in
                       ((8, 6), (12, 10), (16, 14), (20, 18)))
        if extended >= 3:
            return "OPEN HAND"
        if extended <= 1:
            return "FIST"
        return "PARTIAL HAND"

    def fingertip(self):
        return self.update()

    def tracking_status(self):
        with self._lock:
            if self.camera_error:
                return self.camera_error
            if self.last_frame is None:
                return "Waiting for camera frames"
            if self.last_landmarks is None:
                return "No hand: show an open palm, well lit and close to camera"
            return "Hand landmarks detected"

    def pygame_preview(self, pygame, size):
        with self._lock:
            frame = self.last_frame.copy() if self.last_frame is not None else None
            landmarks = self.last_landmarks
        if frame is None:
            return None
        if landmarks is not None:
            self.drawer.draw_landmarks(frame, landmarks, self.connections)
            point = landmarks.landmark[8]
            h, w = frame.shape[:2]
            cv2.circle(frame, (int(point.x * w), int(point.y * h)), 9, (255, 235, 30), -1)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return pygame.transform.smoothscale(
            pygame.surfarray.make_surface(frame.swapaxes(0, 1)), size)

    def close(self):
        self._running = False
        self.capture.release()
        self._thread.join(timeout=1.0)
        self.hands.close()
