import os
import random
from datetime import datetime, timedelta
import pandas as pd
from alerts import CAMERAS_DB, SETTLEMENT, calculate_distance_km

def generate_synthetic_logs(days: int = 30, total_records: int = 180) -> pd.DataFrame:
    #Генерирует реалистичный архив срабатываний фотоловушек за указанный период.
    random.seed(42)
    os.makedirs("data", exist_ok=True)

    species_pool = [
        ("Amur tiger", "Амурский тигр"),
        ("brown bear", "Бурый медведь"),
        ("wild boar", "Кабан"),
        ("red deer", "Изюбрь"),
        ("fox", "Лисица")
    ]
    weights = [0.18, 0.22, 0.25, 0.20, 0.15]

    camera_names = list(CAMERAS_DB.keys())
    end_date = datetime.now()
    records = []

    for _ in range(total_records):
        day_offset = random.randint(0, days - 1)
        event_date = end_date - timedelta(days=day_offset)
        sp_en, sp_ru = random.choices(species_pool, weights=weights, k=1)[0]

        if sp_en in ["Amur tiger", "brown bear"]:
            hour = random.choice([20, 21, 22, 23, 0, 1, 2, 3, 4, 5, 6, 18])
        else:
            hour = random.randint(6, 20)

        timestamp = event_date.replace(
            hour=hour,
            minute=random.randint(0, 59),
            second=random.randint(0, 59)
        )

        if day_offset <= 7 and sp_en in ["Amur tiger", "brown bear"]:
            cam_id = random.choices(camera_names, weights=[0.2, 0.3, 0.5], k=1)[0]
        else:
            cam_id = random.choices(camera_names, weights=[0.55, 0.30, 0.15], k=1)[0]

        cam_coords = CAMERAS_DB[cam_id]
        dist_km = calculate_distance_km(
            cam_coords["lat"], cam_coords["lon"],
            SETTLEMENT["lat"], SETTLEMENT["lon"]
        )

        if sp_en in ["Amur tiger", "brown bear"] and dist_km <= 3.0:
            status = "Критично"
        elif sp_en in ["Amur tiger", "brown bear"] and dist_km <= 10.0:
            status = "Внимание"
        else:
            status = "Норма"

        records.append({
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "date": timestamp.strftime("%Y-%m-%d"),
            "hour": hour,
            "camera_id": cam_id,
            "lat": cam_coords["lat"],
            "lon": cam_coords["lon"],
            "distance_km": dist_km,
            "species_en": sp_en,
            "species_ru": sp_ru,
            "confidence": round(random.uniform(0.72, 0.98), 2),
            "status": status
        })

    df = pd.DataFrame(records).sort_values("timestamp").reset_index(drop=True)
    output_path = "data/camera_logs.csv"
    df.to_csv(output_path, index=False, encoding="utf-8")
    print(f"Успешно сгенерировано {len(df)} записей в {output_path}")
    return df

if __name__ == "__main__":
    generate_synthetic_logs()
