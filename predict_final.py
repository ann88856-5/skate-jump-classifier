import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
import torch
import torch.nn as nn
from pathlib import Path
from scoring import get_score, BASE_VALUES

# --- 1. НАСТРОЙКИ ---
VIDEO_PATH = "test_video.mp4" 
MODEL_PATH = "pose_landmarker_full.task"
LSTM_MODEL_PATH = "dataset/best_model_final.pt" 
CLASSES = ["Axel", "Flip", "Loop", "Lutz", "Salchow", "Toeloop"]
ROT_CLASSES = ["Чисто", "q (1/4)", "< (Недокрут)", "<< (Даунгрейд)"]

# --- 2. АРХИТЕКТУРА (Твоя старая) ---
class JumpLSTM(nn.Module):
    def __init__(self, input_dim, hidden_dim=128, num_classes=6):
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden_dim, num_layers=2, batch_first=True, dropout=0.3, bidirectional=True)
        self.dropout = nn.Dropout(0.3)
        self.fc = nn.Linear(hidden_dim * 2, num_classes)
    def forward(self, x):
        out, _ = self.lstm(x)
        return self.fc(self.dropout(torch.max(out, dim=1)[0]))

model = JumpLSTM(input_dim=99)
model.load_state_dict(torch.load(LSTM_MODEL_PATH, map_location=torch.device('cpu')))
model.eval()

# --- 3. ИЗВЛЕЧЕНИЕ ДАННЫХ ---
print(f"Анализ видео: {VIDEO_PATH}...")
cap = cv2.VideoCapture(VIDEO_PATH)
frames_landmarks = []
base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
options = vision.PoseLandmarkerOptions(base_options=base_options, running_mode=vision.RunningMode.VIDEO)
landmarker = vision.PoseLandmarker.create_from_options(options)

fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
frame_idx = 0

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
    results = landmarker.detect_for_video(mp_image, int(frame_idx * (1000.0 / fps)))
    frame_idx += 1
    if results.pose_landmarks:
        frames_landmarks.append([[lm.x, lm.y, lm.z] for lm in results.pose_landmarks[0]])
    else:
        if frames_landmarks: frames_landmarks.append(frames_landmarks[-1])
        else: frames_landmarks.append([[0.0, 0.0, 0.0]] * 33)
cap.release()

positions = np.array(frames_landmarks, dtype=np.float32)
# Нормализация
left_hip, right_hip = positions[:, 23, :], positions[:, 24, :]
positions = positions - np.expand_dims((left_hip + right_hip) / 2.0, axis=1)

# --- 4. ГЕОМЕТРИЧЕСКИЙ РАСЧЕТ НЕДОКРУТА (Вариант 1) ---
# Берем векторы таза (от левого бедра к правому) и считаем, насколько они повернулись
hips_vectors = right_hip - left_hip
angles = np.arctan2(hips_vectors[:, 1], hips_vectors[:, 0]) # Угол в радианах
angles_deg = np.degrees(angles)

# Считаем НАКОПЛЕННЫЙ угол поворота (разница между концом и началом прыжка)
# Для теста берем просто максимальный разброс углов в видео (как будто фигурист крутился)
# В реальности тут нужен детектор отрыва от льда, но для демо сойдет разница между max и min
total_rotation = np.max(angles_deg) - np.min(angles_deg) 
# Переводим в количество оборотов (360 градусов = 1 оборот)
turns = abs(total_rotation) / 360.0 

# Определяем недокрут (Эвристика для демо: если меньше 2.8 оборотов, значит тройной недокручен)
# В реальности: надо сравнивать с ожидаемым (3.0 для тройного)
rotation_type = 0 # Чисто
if turns < 0.75:
    rotation_type = 3 # << Даунгрейд (сделал меньше 3/4 оборота)
elif turns < 2.75:
    rotation_type = 2 # < Недокрут
elif turns < 2.9:
    rotation_type = 1 # q

# --- 5. ПРЕДСКАЗАНИЕ ТИПА ПРЫЖКА ---
# Берем сжатые данные для нейросети
n_frames = positions.shape[0]
indices = np.linspace(0, n_frames - 1, 300).astype(int)
X_test = torch.tensor(positions[indices].reshape(1, 300, -1), dtype=torch.float32)

with torch.no_grad():
    probs = torch.softmax(model(X_test), dim=1)[0]
    pred_idx = torch.argmax(probs).item()

jump_name = CLASSES[pred_idx]
conf = probs[pred_idx].item() * 100

# --- 6. РАСЧЕТ БАЛЛОВ (Логика ISU) ---
final_base, full_base, goe_penalty = get_score(jump_name, rotation_type)

# --- 7. ВЫВОД ДЛЯ ПРЕПОДА ---
print("\n" + "="*40)
print(f"ОПРЕДЕЛЕННЫЙ ПРЫЖОК: {jump_name} (Уверенность: {conf:.1f}%)")
print(f"РАСЧЕТНЫЕ ОБОРОТЫ (по геометрии): {turns:.2f}")
print(f"ТИП НЕДОКРУТА: {ROT_CLASSES[rotation_type]}")
print("-" * 40)
print(f"Базовая стоимость (ISU): {full_base} баллов")
if rotation_type > 0:
    print(f"Стоимость с учетом недокрута: {final_base} баллов")
    print(f"Снижение GOE: {goe_penalty} баллов")
print("="*40)