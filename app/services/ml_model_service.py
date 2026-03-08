"""
Custom Machine Learning Model Service for Legal Reasoning.
Supports training on custom datasets and inference for legal queries.
"""

import os
import json
import pickle
import re
import numpy as np
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import logging

# ML Libraries
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split

# TensorFlow import with fallback
try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    TENSORFLOW_AVAILABLE = True
except ImportError as e:
    TENSORFLOW_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning(f"TensorFlow not available: {e}. Training functionality will be disabled.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LegalMLModel:
    """
    Custom ML Model for Legal Question Answering.
    Uses TF-IDF for feature extraction and Neural Network for classification.
    """

    def __init__(self, model_dir: str = "models", dataset_dir: str = "ml_dataset"):
        """
        Initialize ML Model.
        
        Args:
            model_dir: Directory to save/load trained models
            dataset_dir: Directory containing training data
        """
        self.model_dir = Path(model_dir)
        self.dataset_dir = Path(dataset_dir)
        self.model_dir.mkdir(exist_ok=True)
        
        # Model components
        self.vectorizer = None
        self.classifier = None
        self.qa_pairs = []  # Store question-answer pairs for retrieval
        self.categories = []  # Legal categories
        
        # Paths
        self.vectorizer_path = self.model_dir / "vectorizer.pkl"
        self.classifier_path = self.model_dir / "classifier.h5"
        self.qa_pairs_path = self.model_dir / "qa_pairs.json"
        self.categories_path = self.model_dir / "categories.json"
        
        # Try to load existing model
        self._load_model()

    def _load_model(self):
        """Load pre-trained model if exists."""
        try:
            if self.vectorizer_path.exists():
                with open(self.vectorizer_path, 'rb') as f:
                    self.vectorizer = pickle.load(f)
                logger.info("✓ Vectorizer loaded")
            
            if self.classifier_path.exists() and TENSORFLOW_AVAILABLE:
                self.classifier = keras.models.load_model(self.classifier_path)
                logger.info("✓ Classifier loaded")
            elif self.classifier_path.exists() and not TENSORFLOW_AVAILABLE:
                logger.warning("⚠ Classifier model exists but TensorFlow is not available")
            
            if self.qa_pairs_path.exists():
                with open(self.qa_pairs_path, 'r', encoding='utf-8') as f:
                    self.qa_pairs = json.load(f)
                logger.info(f"✓ Loaded {len(self.qa_pairs)} Q&A pairs")
            
            if self.categories_path.exists():
                with open(self.categories_path, 'r', encoding='utf-8') as f:
                    self.categories = json.load(f)
                logger.info(f"✓ Loaded {len(self.categories)} categories")
                
        except Exception as e:
            logger.warning(f"Could not load existing model: {e}")

    def load_training_data(self) -> Tuple[List[str], List[str], List[str]]:
        """
        Load training data from dataset folder.
        Expected format:
        - ml_dataset/
          - training_data.json (format: [{"question": "...", "answer": "...", "category": "..."}])
          OR
          - questions.txt (one per line)
          - answers.txt (one per line, matching questions)
          - categories.txt (one per line, matching questions)
        
        Returns:
            Tuple of (questions, answers, categories)
        """
        questions = []
        answers = []
        categories = []
        
        # Try JSON format first
        json_candidates = [
            self.dataset_dir / "training_data.json",
            self.dataset_dir / "training_data_structured.json",
        ]
        existing_json_files = [p for p in json_candidates if p.exists()]

        if existing_json_files:
            for json_path in existing_json_files:
                logger.info(f"Loading data from {json_path}")
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # Support both classic QA format and structured law format.
                # Accepted structured item keys:
                # {"act", "section", "title", "description", "punishment_reference", "keywords"}
                records = data.get("laws", []) if isinstance(data, dict) else data

                for item in records:
                    if not isinstance(item, dict):
                        continue

                    # Classic QA item format
                    if item.get('question') and item.get('answer'):
                        q = item.get('question', '').strip()
                        a = item.get('answer', '').strip()
                        if q and a:
                            questions.append(q)
                            answers.append(a)
                            categories.append(item.get('category', 'general'))
                        continue

                    # Structured law item format
                    if item.get('act') and item.get('section') and item.get('title'):
                        generated = self._generate_qa_from_structured_law(item)
                        for qa in generated:
                            questions.append(qa['question'])
                            answers.append(qa['answer'])
                            categories.append(qa['category'])

            logger.info(f"✓ Loaded {len(questions)} samples from JSON files (including structured-law expansion)")
            return questions, answers, categories
        
        # Try text file format
        questions_file = self.dataset_dir / "questions.txt"
        answers_file = self.dataset_dir / "answers.txt"
        categories_file = self.dataset_dir / "categories.txt"
        
        if questions_file.exists() and answers_file.exists():
            logger.info("Loading data from text files")
            with open(questions_file, 'r', encoding='utf-8') as f:
                questions = [line.strip() for line in f if line.strip()]
            
            with open(answers_file, 'r', encoding='utf-8') as f:
                answers = [line.strip() for line in f if line.strip()]
            
            if categories_file.exists():
                with open(categories_file, 'r', encoding='utf-8') as f:
                    categories = [line.strip() for line in f if line.strip()]
            else:
                categories = ['general'] * len(questions)
            
            # Ensure all lists have the same length
            min_len = min(len(questions), len(answers), len(categories))
            questions = questions[:min_len]
            answers = answers[:min_len]
            categories = categories[:min_len]
            
            logger.info(f"✓ Loaded {len(questions)} samples from text files")
            return questions, answers, categories
        
        raise FileNotFoundError(
            f"No training data found in {self.dataset_dir}. "
            "Please add training_data.json or questions.txt/answers.txt"
        )

    def _generate_qa_from_structured_law(self, law_item: Dict) -> List[Dict[str, str]]:
        """
        Convert one structured law item into multiple QA samples.

        Input format example:
        {
          "act": "Motor Vehicles Act, 1988",
          "section": "4",
          "title": "Age limit for driving motor vehicles",
          "description": "...",
          "punishment_reference": "Section 181 – Driving without licence",
          "keywords": ["driving age", ...]
        }
        """
        act = str(law_item.get('act', '')).strip()
        section = str(law_item.get('section', '')).strip()
        title = str(law_item.get('title', '')).strip()
        description = str(law_item.get('description', '')).strip()
        punishment_reference = str(
            law_item.get('punishment_reference', law_item.get('punishment', ''))
        ).strip()
        keywords = law_item.get('keywords', []) or []

        if not (act and section and title):
            return []

        section_label = section if section.lower().startswith('section') else f"Section {section}"

        answer_parts = [f"{section_label} of {act} covers: {title}."]
        if description:
            answer_parts.append(description)
        if punishment_reference:
            answer_parts.append(f"Punishment/related reference: {punishment_reference}.")
        answer = " ".join(answer_parts)

        normalized_title = re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_') or 'general'

        base_questions = [
            f"What is {act} section {section}?",
            f"Explain section {section} of {act}",
            f"What does section {section} say in {act}?",
            f"{title}",
            f"What is the punishment reference for {act} section {section}?",
        ]

        for keyword in keywords[:5]:
            kw = str(keyword).strip()
            if kw:
                base_questions.append(f"{kw} under {act}")

        unique_questions = list(dict.fromkeys(q.strip() for q in base_questions if q.strip()))

        return [
            {
                "question": q,
                "answer": answer,
                "category": normalized_title
            }
            for q in unique_questions
        ]

    def train(self, questions: List[str], answers: List[str], categories: List[str],
              epochs: int = 50, batch_size: int = 32):
        """
        Train the ML model on provided data.
        
        Args:
            questions: List of question texts
            answers: List of answer texts
            categories: List of legal categories
            epochs: Number of training epochs
            batch_size: Batch size for training
        """
        if len(questions) == 0:
            raise ValueError("Cannot train with empty dataset")
        
        logger.info(f"Training on {len(questions)} samples...")
        
        # Store Q&A pairs for retrieval
        self.qa_pairs = [
            {"question": q, "answer": a, "category": c}
            for q, a, c in zip(questions, answers, categories)
        ]
        
        # Get unique categories
        unique_categories = sorted(list(set(categories)))
        self.categories = unique_categories
        category_to_idx = {cat: idx for idx, cat in enumerate(unique_categories)}
        
        # Convert categories to labels
        labels = np.array([category_to_idx[cat] for cat in categories])
        
        # Create TF-IDF vectorizer
        logger.info("Creating TF-IDF features...")
        self.vectorizer = TfidfVectorizer(
            max_features=5000,
            ngram_range=(1, 3),
            max_df=0.8,
            min_df=2,
            stop_words='english'
        )
        
        X = self.vectorizer.fit_transform(questions).toarray()
        
        # Split data
        X_train, X_val, y_train, y_val = train_test_split(
            X, labels, test_size=0.2, random_state=42
        )
        
        # Build neural network classifier
        logger.info("Building neural network...")
        self.classifier = keras.Sequential([
            layers.Input(shape=(X.shape[1],)),
            layers.Dense(256, activation='relu'),
            layers.Dropout(0.3),
            layers.Dense(128, activation='relu'),
            layers.Dropout(0.3),
            layers.Dense(64, activation='relu'),
            layers.Dropout(0.2),
            layers.Dense(len(unique_categories), activation='softmax')
        ])
        
        self.classifier.compile(
            optimizer='adam',
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        # Train model
        logger.info("Training classifier...")
        history = self.classifier.fit(
            X_train, y_train,
            validation_data=(X_val, y_val),
            epochs=epochs,
            batch_size=batch_size,
            verbose=1
        )
        
        # Evaluate
        val_loss, val_acc = self.classifier.evaluate(X_val, y_val, verbose=0)
        logger.info(f"✓ Training complete! Validation accuracy: {val_acc:.2%}")
        
        # Save model
        self._save_model()
        
        return history

    def _save_model(self):
        """Save trained model components."""
        logger.info("Saving model...")
        
        # Save vectorizer
        with open(self.vectorizer_path, 'wb') as f:
            pickle.dump(self.vectorizer, f)
        
        # Save classifier
        self.classifier.save(self.classifier_path)
        
        # Save Q&A pairs
        with open(self.qa_pairs_path, 'w', encoding='utf-8') as f:
            json.dump(self.qa_pairs, f, ensure_ascii=False, indent=2)
        
        # Save categories
        with open(self.categories_path, 'w', encoding='utf-8') as f:
            json.dump(self.categories, f, ensure_ascii=False, indent=2)
        
        logger.info("✓ Model saved successfully")

    def predict_category(self, question: str) -> Tuple[str, float]:
        """
        Predict the legal category for a question.
        
        Args:
            question: User's question
            
        Returns:
            Tuple of (category, confidence)
        """
        if self.classifier is None or self.vectorizer is None:
            return "general", 0.5
        
        # Vectorize question
        X = self.vectorizer.transform([question]).toarray()
        
        # Predict
        predictions = self.classifier.predict(X, verbose=0)
        predicted_idx = np.argmax(predictions[0])
        confidence = float(predictions[0][predicted_idx])
        
        category = self.categories[predicted_idx]
        return category, confidence

    def get_answer(self, question: str, top_k: int = 3) -> Dict:
        """
        Get answer for a question using similarity matching.
        
        Args:
            question: User's question
            top_k: Number of similar questions to consider
            
        Returns:
            Dict with answer, confidence, and legal references
        """
        if not self.qa_pairs:
            return {
                "answer": "Model not trained yet. Please train the model first.",
                "confidence": 0.0,
                "category": "general",
                "references": []
            }
        
        # Predict category
        category, cat_confidence = self.predict_category(question)
        
        # Find most similar questions
        question_texts = [pair['question'] for pair in self.qa_pairs]
        
        if self.vectorizer is None:
            # Fallback: return first answer
            return {
                "answer": self.qa_pairs[0]['answer'],
                "confidence": 0.3,
                "category": category,
                "references": []
            }
        
        # Vectorize all questions + query
        all_texts = question_texts + [question]
        vectors = self.vectorizer.transform(all_texts).toarray()
        
        # Calculate similarities
        query_vector = vectors[-1:]
        qa_vectors = vectors[:-1]
        similarities = cosine_similarity(query_vector, qa_vectors)[0]
        
        # Get top-k most similar
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        top_similarities = similarities[top_indices]
        
        # Use the most similar answer
        best_idx = top_indices[0]
        best_similarity = top_similarities[0]
        
        best_answer = self.qa_pairs[best_idx]['answer']
        best_category = self.qa_pairs[best_idx]['category']
        
        # Calculate combined confidence
        confidence = (best_similarity + cat_confidence) / 2
        
        # Extract legal references from answer
        references = self._extract_references(best_answer)
        
        return {
            "answer": best_answer,
            "confidence": float(confidence),
            "category": best_category,
            "references": references,
            "similar_questions": [
                {
                    "question": self.qa_pairs[idx]['question'],
                    "similarity": float(similarities[idx])
                }
                for idx in top_indices[:3]
            ]
        }

    def _extract_references(self, text: str) -> List[Dict]:
        """Extract legal references from text."""
        import re
        references = []
        
        # Pattern for section references (e.g., Section 302 IPC, BNS Section 103)
        patterns = [
            r'Section\s+(\d+[A-Z]?)\s+([A-Z]+)',  # Section 302 IPC
            r'([A-Z]+)\s+Section\s+(\d+[A-Z]?)',  # IPC Section 302
            r'Article\s+(\d+[A-Z]?)\s+of\s+([^,\.]+)',  # Article 21 of Constitution
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                if 'Article' in match.group(0):
                    section_num = match.group(1)
                    act_name = match.group(2).strip()
                else:
                    groups = match.groups()
                    if groups[0].isdigit() or groups[0][:-1].isdigit():
                        section_num = groups[0]
                        act_name = groups[1]
                    else:
                        act_name = groups[0]
                        section_num = groups[1]
                
                references.append({
                    "section": section_num,
                    "act": act_name,
                    "description": ""
                })
        
        return references[:5]  # Limit to 5 references

    def is_trained(self) -> bool:
        """Check if model is trained."""
        return (self.classifier is not None and 
                self.vectorizer is not None and 
                len(self.qa_pairs) > 0)

    def get_model_info(self) -> Dict:
        """Get information about the current model."""
        return {
            "is_trained": self.is_trained(),
            "num_qa_pairs": len(self.qa_pairs),
            "num_categories": len(self.categories),
            "categories": self.categories,
            "model_dir": str(self.model_dir),
            "dataset_dir": str(self.dataset_dir)
        }
