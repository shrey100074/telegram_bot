from transformers import CLIPProcessor, CLIPModel
from PIL import Image
import torch
from config import CLASSIFIER_LABELS, CLASSIFIER_PROMPTS

class ZeroShotClassifier:
    def __init__(self, model_name="openai/clip-vit-base-patch32"):
        """
        Initializes the zero-shot classifier by loading the pre-trained CLIP model.
        """
        print("Loading AI Classifier Model... (This may take a moment on first run)")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = CLIPModel.from_pretrained(model_name).to(self.device)
        self.processor = CLIPProcessor.from_pretrained(model_name)
        print("AI Classifier Model loaded successfully.")

    def classify_image(self, image_path):
        """
        Classifies an image using zero-shot learning with predefined civic issue prompts.
       
        Args:
            image_path (str): The file path to the image.

        Returns:
            str: The predicted issue label with the highest confidence.
        """
        try:
            image = Image.open(image_path)
           
            # Prepare inputs for the model
            inputs = self.processor(
                text=CLASSIFIER_PROMPTS,
                images=image,
                return_tensors="pt",
                padding=True
            ).to(self.device)

            # Get similarity scores from the model
            with torch.no_grad():
                outputs = self.model(**inputs)
           
            logits_per_image = outputs.logits_per_image
            probs = logits_per_image.softmax(dim=1)
           
            # Find the label with the highest probability
            best_class_idx = probs.argmax().item()
            predicted_label = CLASSIFIER_LABELS[best_class_idx]
            confidence = probs.max().item()

            print(f"AI Classification complete. Predicted: {predicted_label} with confidence: {confidence:.2f}")
            return predicted_label

        except Exception as e:
            print(f"Error during image classification: {e}")
            return "Unclassified"

# Create a single instance to be used by the bot
ai_classifier = ZeroShotClassifier()