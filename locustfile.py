from locust import HttpUser, task, between
import os

class SkateUser(HttpUser):
    # Пауза между запросами (от 1 до 3 секунд)
    wait_time = between(1, 3)

    @task
    def analyze_video(self):
        # Путь к тестовому видео
        video_path = "test_video.mp4.mp4" 

        if not os.path.exists(video_path):
            print(f"Файл {video_path} не найден!")
            return

        # Отправляем файл на анализ
        with open(video_path, "rb") as f:
            files = {'file': (os.path.basename(video_path), f, 'video/mp4')}
            self.client.post("/analyze", files=files, name="/analyze")