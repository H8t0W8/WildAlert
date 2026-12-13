import math
import requests

CAMERAS_DB = {
    "CAM-01 (Глубокая тайга)": {"lat": 43.2510, "lon": 131.4210},
    "CAM-02 (Речной перекат)": {"lat": 43.1850, "lon": 131.4890},
    "CAM-03 (Окраина п. Барабаш)": {"lat": 43.1915, "lon": 131.5030},
}

SETTLEMENT = {"name": "п. Барабаш", "lat": 43.1950, "lon": 131.5120}

def calculate_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    #Вычисляет расстояние между двумя точками в километрах (формула гаверсинусов).
    earth_radius_km = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(earth_radius_km * c, 2)

def evaluate_danger(objects: list[dict], camera_id: str) -> list[dict]:
    #Оценивает уровень опасности на основе найденных объектов и дистанции до жилья.
    cam_coords = CAMERAS_DB[camera_id]
    dist_km = calculate_distance_km(
        cam_coords["lat"], cam_coords["lon"],
        SETTLEMENT["lat"], SETTLEMENT["lon"]
    )
    map_link = f"https://yandex.ru{cam_coords['lon']},{cam_coords['lat']}&z=14&l=sat"

    alerts = []
    categories = [obj["category"] for obj in objects]
    predators = [
        obj for obj in objects
        if obj["species"] in ["Amur tiger", "brown bear"] and (obj["species_conf"] or 0) >= 0.55
    ]

    if "person" in categories and predators:
        alerts.append({
            "level": "critical",
            "distance": dist_km,
            "message": (
                f"🆘 ЭКСТРЕННАЯ ТРЕВОГА! Хищник и человек в одном кадре!\n"
                f"Камера: {camera_id} ({dist_km} км от {SETTLEMENT['name']}).\n"
                f"Точка на карте: {map_link}"
            )
        })
        return alerts

    for pred in predators:
        species_ru = "Амурский тигр" if pred["species"] == "Amur tiger" else "Бурый медведь"
        if dist_km <= 3.0:
            alerts.append({
                "level": "critical",
                "distance": dist_km,
                "message": (
                    f"🚨 КРИТИЧЕСКАЯ ОПАСНОСТЬ: {species_ru} вплотную к жилью ({dist_km} км от {SETTLEMENT['name']})!\n"
                    f"Камера: {camera_id}. Уверенность ИИ: {int(pred['species_conf'] * 100)}%.\n"
                    f"Координаты: {map_link}"
                )
            })
        elif dist_km <= 10.0:
            alerts.append({
                "level": "warning",
                "distance": dist_km,
                "message": (
                    f"⚠️ ВНИМАНИЕ: {species_ru} замечен в буферной зоне ({dist_km} км от {SETTLEMENT['name']}).\n"
                    f"Камера: {camera_id}. Усилить наблюдение."
                )
            })

    return alerts

def send_telegram_alert(message: str, bot_token: str, chat_id: str) -> bool:
    #Отправляет уведомление оперативному дежурному в Telegram.
    if not bot_token or not chat_id:
        return False
    url = f"https://telegram.org{bot_token}/sendMessage"
    try:
        resp = requests.post(url, json={"chat_id": chat_id, "text": message}, timeout=5)
        return resp.status_code == 200
    except requests.RequestException:
        return False
