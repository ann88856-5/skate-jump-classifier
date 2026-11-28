# Документация API «SkateJumpClasifier»

Данный документ описывает программный интерфейс (API) серверной части приложения, разработанной на FastAPI. Сервер запускается локально по адресу `http://127.0.0.1:8000`.

## 1. Анализ видео
**Метод:** `POST`
**Эндпоинт:** `/analyze`

Принимает видеофайл, выполняет его анализ (наложение скелета, классификация прыжка, подсчёт оборотов) и сохраняет результат в базу данных.

### Параметры запроса (form-data):
*   `file` (file) — обязательный параметр. Видеофайл в формате MP4 или MOV.

### Пример запроса (cURL):
```bash
curl -X 'POST' \
  'http://127.0.0.1:8000/analyze' \
  -H 'accept: application/json' \
  -H 'Content-Type: multipart/form-data' \
  -F 'file=@video.mp4;type=video/mp4'

### Пример успешного ответа:

{
  "session_id": 1,
  "jump_type": "Axel",
  "confidence": 0.936,
  "rotations": 2.73,
  "all_probs": {
    "Axel": 0.936,
    "Flip": 0.021,
    "Loop": 0.015,
    "Lutz": 0.010,
    "Salchow": 0.010,
    "Toeloop": 0.008
  },
  "skeleton_url": "/videos/skeleton_video.mp4"
}