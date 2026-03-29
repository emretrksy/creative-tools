"""
el ile ekran kontrolü - mediapipe tasks api
python 3.10+ uyumlu
"""

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
from pynput.mouse import Controller, Button
import os
import sys
import urllib.request
from tqdm import tqdm

# indirme çubuğu için yardımcı sınıf
class DownloadProgressBar(tqdm):
    def update_to(self, b=1, bsize=1, tsize=None):
        if tsize is not None:
            self.total = tsize
        self.update(b * bsize - self.n)

def download_model():
    """eksikse model dosyasını indirir ve progress bar gösterir"""
    model_path = "hand_landmarker.task"
    url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
    
    if not os.path.exists(model_path):
        print("model indiriliyor...")
        try:
            with DownloadProgressBar(unit='B', unit_scale=True, miniters=1, desc="hand_landmarker.task") as t:
                urllib.request.urlretrieve(url, filename=model_path, reporthook=t.update_to)
            print("model başarıyla indirildi.")
        except Exception as e:
            print(f"indirme hatası: {e}\nlütfen şu adresten manuel indirin: {url}")
            sys.exit(1)
            
    return model_path

# mediapipe ayarları
model_path = download_model()
base_options = python.BaseOptions(model_asset_path=model_path)
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=1,
    min_hand_detection_confidence=0.7
)
detector = vision.HandLandmarker.create_from_options(options)

# fare kontrolcüsü
mouse = Controller()

# ekran çözünürlüğü (kendi ekranına göre ayarlayabilirsin ben benimkine göre koydum)
screen_width, screen_height = 1920, 1080

# kamera başlatma
cap = cv2.VideoCapture(0)

# pencere ayarları
cv2.namedWindow("frame", cv2.WINDOW_NORMAL)
cv2.resizeWindow("frame", 640, 400) # başlangıç boyutunu da buradan ayarlayabilirsiniz

# durum değişkenleri
text = "el acik"
mouse_pressed = False
previous_mouse_position = (0, 0)
smooth_factor = 0.7
bottom_margin = 0.15

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    # aynalama ve format dönüşümü
    frame = cv2.flip(frame, 1)
    h, w, c = frame.shape
    
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
    
    # el tespiti
    detection_result = detector.detect(mp_image)
    
    if detection_result.hand_landmarks:
        hand_landmarks = detection_result.hand_landmarks[0]
        
        # iskelet çizimi için bağlantılar
        connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),
            (5, 6), (6, 7), (7, 8),
            (9, 10), (10, 11), (11, 12),
            (13, 14), (14, 15), (15, 16),
            (17, 18), (18, 19), (19, 20),
            (0, 5), (5, 9), (9, 13), (13, 17),
        ]
        
        # iskelet çizgileri
        for start, end in connections:
            start_x = int(hand_landmarks[start].x * w)
            start_y = int(hand_landmarks[start].y * h)
            end_x = int(hand_landmarks[end].x * w)
            end_y = int(hand_landmarks[end].y * h)
            cv2.line(frame, (start_x, start_y), (end_x, end_y), (0, 255, 0), 2)
        
        # eklem noktaları
        for landmark in hand_landmarks:
            x = int(landmark.x * w)
            y = int(landmark.y * h)
            cv2.circle(frame, (x, y), 4, (255, 0, 0), -1)
        
        # işaret parmağı ucu (indeks 8)
        finger_tip = hand_landmarks[8]
        cx, cy = int(finger_tip.x * w), int(finger_tip.y * h)
        
        # imleci ekrana oranla
        x = int(finger_tip.x * screen_width)
        y = int(finger_tip.y * screen_height * (1 + bottom_margin))
        
        # hareketi yumuşat
        smooth_x = int(smooth_factor * previous_mouse_position[0] + (1 - smooth_factor) * x)
        smooth_y = int(smooth_factor * previous_mouse_position[1] + (1 - smooth_factor) * y)
        
        # titremeyi önlemek için hareket eşiği
        if abs(smooth_x - previous_mouse_position[0]) > 3 or abs(smooth_y - previous_mouse_position[1]) > 3:
            mouse.position = (smooth_x, smooth_y)
            previous_mouse_position = (smooth_x, smooth_y)
        
        # işaret parmağını vurgula
        cv2.circle(frame, (cx, cy), 10, (255, 0, 0), cv2.FILLED)
        
        # açık parmakları say
        fingers_open = 0
        if hand_landmarks[8].y < hand_landmarks[6].y: fingers_open += 1
        if hand_landmarks[12].y < hand_landmarks[10].y: fingers_open += 1
        if hand_landmarks[16].y < hand_landmarks[14].y: fingers_open += 1
        if hand_landmarks[20].y < hand_landmarks[18].y: fingers_open += 1
        if hand_landmarks[4].x < hand_landmarks[2].x: fingers_open += 1
        
        # tıklama mantığı (sol tık)
        if fingers_open > 2:
            text = "el acik"
        else:
            if text == "el acik" and not mouse_pressed:
                mouse.click(Button.left, 1)
            text = "el kapali"
            
        cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # çift tıklama (başparmak ve serçe parmak yakınlığı)
        distance_thumb_pinky = np.linalg.norm(
            np.array([hand_landmarks[4].x, hand_landmarks[4].y, hand_landmarks[4].z]) -
            np.array([hand_landmarks[20].x, hand_landmarks[20].y, hand_landmarks[20].z])
        )
        if distance_thumb_pinky < 0.05 and not mouse_pressed:
            mouse.click(Button.left, 2)
        
        # basılı tutarak sürükleme (başparmak ve orta parmak yakınlığı)
        distance_thumb_middle = np.linalg.norm(
            np.array([hand_landmarks[4].x, hand_landmarks[4].y, hand_landmarks[4].z]) -
            np.array([hand_landmarks[12].x, hand_landmarks[12].y, hand_landmarks[12].z])
        )
        
        if distance_thumb_middle < 0.07:
            if not mouse_pressed:
                mouse.press(Button.left)
                mouse_pressed = True
        else:
            if mouse_pressed and distance_thumb_middle > 0.15:
                mouse.release(Button.left)
                mouse_pressed = False

    # alt kısımdaki ölü alanı kırp
    cropped_frame = frame[:int(h * (1 - bottom_margin)), :, :]
    cv2.imshow("frame", cropped_frame)
    
    # q tuşu veya pencere çarpısı ile çıkış kontrolü
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
    if cv2.getWindowProperty("frame", cv2.WND_PROP_VISIBLE) < 1:
        break

cap.release()
cv2.destroyAllWindows()