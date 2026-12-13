from PIL import Image
from ultralytics import YOLO
from transformers import pipeline

class WildlifeMonitorModel:
    """Детектор объектов на фотоловушках с определением."""

    def __init__(self) -> None:
        self.detector = YOLO("yolov8n.pt")
        # Используем нативно поддерживаемую модель CLIP от OpenAI для Zero-Shot классификации
        self.classifier = pipeline(
            task="zero-shot-image-classification",
            model="openai/clip-vit-base-patch32"
        )

    def analyze_image(self, image: Image.Image) -> dict:
        """Ищет объекты на кадре и определяет вид животного."""
        candidate_species = [
            "Amur tiger",
            "brown bear",
            "wild boar",
            "red deer",
            "fox"
        ]
        results = self.detector(image, conf=0.4)[0]
        detected_objects = []

        for box in results.boxes:
            cls_name = results.names[int(box.cls[0])]
            conf = round(float(box.conf[0]), 2)
            x1, y1, x2, y2 = map(int, box.xyxy[0])

            obj_info = {
                "category": "person" if cls_name == "person" else "animal",
                "confidence": conf,
                "species": None,
                "species_conf": None
            }

            if cls_name != "person" and cls_name in ["bear", "cat", "dog", "horse", "sheep", "cow"]:
                crop = image.crop((x1, y1, x2, y2))
                preds = self.classifier(crop, candidate_labels=candidate_species)
                obj_info["species"] = preds[0]["label"]
                obj_info["species_conf"] = round(float(preds[0]["score"]), 2)

            detected_objects.append(obj_info)

        annotated_img = Image.fromarray(results.plot()[..., ::-1])
        return {"annotated_image": annotated_img, "objects": detected_objects}
