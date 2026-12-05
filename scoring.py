# Базовая стоимость тройных прыжков (ISU 2026/27)
BASE_VALUES = {
    "Toeloop": 4.20, "Salchow": 4.30, "Loop": 4.90, 
    "Flip": 5.30, "Lutz": 5.90, "Axel": 8.00
}

# Стоимость прыжка на один оборот меньше (для <<)
DOWNGRADE_VALUES = {
    "Toeloop": 1.30, "Salchow": 1.30, "Loop": 1.70, 
    "Flip": 1.80, "Lutz": 2.10, "Axel": 3.30
}

def get_score(jump_type, rotation_type):
    """Возвращает (итоговая база, полная база, штраф GOE)"""
    base = BASE_VALUES.get(jump_type, 0)
    
    if rotation_type == 0: # Чисто
        return base, base, 0
    elif rotation_type == 1: # q (1/4)
        return base, base, -1.0 # База та же, GOE минус
    elif rotation_type == 2: # < (Under-rotated)
        return round(base * 0.8, 2), base, -1.5
    elif rotation_type == 3: # << (Downgraded)
        return DOWNGRADE_VALUES.get(jump_type, 0), base, -2.0