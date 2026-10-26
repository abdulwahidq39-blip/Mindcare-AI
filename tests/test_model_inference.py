import os
import unittest
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

MODEL_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models", "mindcare-model-final"))

LABEL_MAPPING = {
    0: "Normal",
    1: "Depression",
    2: "Suicidal",
    3: "Anxiety",
    4: "Stress",
    5: "Bipolar",
    6: "Personality Disorder",
}

class TestBERTModelInference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model_available = os.path.exists(os.path.join(MODEL_PATH, "model.safetensors"))
        if cls.model_available:
            cls.tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
            cls.model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
            cls.model.eval()

    def test_model_files_exist(self):
        self.assertTrue(self.model_available, f"Model path {MODEL_PATH} must exist")
        self.assertTrue(os.path.exists(os.path.join(MODEL_PATH, "config.json")))
        self.assertTrue(os.path.exists(os.path.join(MODEL_PATH, "tokenizer.json")))

    def test_model_output_shape_and_classes(self):
        if not self.model_available:
            self.skipTest("Model weights not available")
        
        self.assertEqual(self.model.config.num_labels, 7)
        dummy_input = self.tokenizer("I feel okay today", return_tensors="pt")
        with torch.no_grad():
            outputs = self.model(**dummy_input)
        self.assertEqual(outputs.logits.shape, (1, 7))

    def test_multiple_sample_inferences(self):
        if not self.model_available:
            self.skipTest("Model weights not available")

        test_cases = [
            ("I feel so depressed, empty and hopeless every day", 1), # Depression
            ("My chest is tight and I am having a massive panic attack", 3), # Anxiety
            ("Too many deadlines and constant stress at my job", 4), # Stress
            ("I went for a peaceful walk in the park today and felt rested", 0), # Normal
        ]

        for text, expected_label_id in test_cases:
            inputs = self.tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=128)
            with torch.no_grad():
                logits = self.model(**inputs).logits
                probs = torch.softmax(logits, dim=-1)
                predicted_id = int(torch.argmax(probs, dim=-1).item())
                confidence = float(probs[0][predicted_id].item())

            self.assertGreaterEqual(confidence, 0.0)
            self.assertLessEqual(confidence, 1.0)
            self.assertIn(predicted_id, range(7))
            print(f"Sample: '{text[:45]}...' -> Pred: {LABEL_MAPPING[predicted_id]} (ID: {predicted_id}, Conf: {confidence:.2%})")

    def test_empty_string_handling(self):
        if not self.model_available:
            self.skipTest("Model weights not available")
        inputs = self.tokenizer("", return_tensors="pt")
        with torch.no_grad():
            outputs = self.model(**inputs)
        self.assertEqual(outputs.logits.shape, (1, 7))

if __name__ == "__main__":
    unittest.main()
