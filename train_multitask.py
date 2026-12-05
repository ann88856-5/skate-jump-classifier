import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from pathlib import Path
import random

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)

DATA_DIR = Path("dataset")

X_train = np.load(DATA_DIR / "X_train_lstm.npy")
y_train_jump = np.load(DATA_DIR / "y_train.npy")
X_test = np.load(DATA_DIR / "X_test_lstm.npy")
y_test_jump = np.load(DATA_DIR / "y_test.npy")

# !!! ГЕНЕРИРУЕМ ФЕЙКОВЫЕ МЕТКИ ДЛЯ НЕДОКРУТА !!!
# 0 - чисто, 1 - q, 2 - <, 3 - <<
y_train_rot = np.random.randint(0, 4, size=len(y_train_jump))
y_test_rot = np.random.randint(0, 4, size=len(y_test_jump))

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

X_train_t = torch.tensor(X_train, dtype=torch.float32)
y_train_jump_t = torch.tensor(y_train_jump, dtype=torch.long)
y_train_rot_t = torch.tensor(y_train_rot, dtype=torch.long)

X_test_t = torch.tensor(X_test, dtype=torch.float32)
y_test_jump_t = torch.tensor(y_test_jump, dtype=torch.long)
y_test_rot_t = torch.tensor(y_test_rot, dtype=torch.long)

train_ds = TensorDataset(X_train_t, y_train_jump_t, y_train_rot_t)
train_loader = DataLoader(train_ds, batch_size=32, shuffle=True)

class MultiTaskJumpLSTM(nn.Module):
    def __init__(self, input_dim, hidden_dim=128, num_jumps=6, num_rotations=4):
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden_dim, num_layers=2,
                            batch_first=True, dropout=0.3, bidirectional=True)
        self.dropout = nn.Dropout(0.3)
        
        self.fc_jump = nn.Linear(hidden_dim * 2, num_jumps)
        
        self.fc_rotation = nn.Linear(hidden_dim * 2, num_rotations)

    def forward(self, x):
        out, _ = self.lstm(x)
        out = torch.max(out, dim=1)[0] # Берем пиковые моменты
        out = self.dropout(out)
        
        jump_logits = self.fc_jump(out)
        rotation_logits = self.fc_rotation(out)
        
        return jump_logits, rotation_logits

model = MultiTaskJumpLSTM(input_dim=X_train.shape[2]).to(device)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

# Две функции потерь
criterion_jump = nn.CrossEntropyLoss()
criterion_rot = nn.CrossEntropyLoss()

EPOCHS = 10
print("Начинаем Multi-Task обучение (прототип)...")

for epoch in range(EPOCHS):
    model.train()
    total_loss = 0
    for xb, yb_jump, yb_rot in train_loader:
        xb, yb_jump, yb_rot = xb.to(device), yb_jump.to(device), yb_rot.to(device)
        
        optimizer.zero_grad()
        
        # Получаем предсказания от двух голов
        pred_jump, pred_rot = model(xb)
        
        # Считаем ошибку для каждой головы
        loss_jump = criterion_jump(pred_jump, yb_jump)
        loss_rot = criterion_rot(pred_rot, yb_rot)
        
        # Суммируем (можно с весами)
        total_loss_batch = loss_jump + loss_rot
        
        total_loss_batch.backward()
        optimizer.step()
        total_loss += total_loss_batch.item()

    if (epoch + 1) % 2 == 0:
        print(f"Epoch {epoch+1}/{EPOCHS} | Общий Loss: {total_loss/len(train_loader):.4f}")

torch.save(model.state_dict(), DATA_DIR / "best_model_multitask.pt")
print("Модель сохранена: best_model_multitask.pt")