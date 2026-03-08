"""
Data Loader for ML Model Training.
Handles loading and preprocessing of legal training data.
"""

import json
import csv
from pathlib import Path
from typing import List, Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class DataLoader:
    """Load and preprocess training data for ML model."""

    def __init__(self, dataset_dir: str = "ml_dataset"):
        """
        Initialize data loader.
        
        Args:
            dataset_dir: Directory containing training data
        """
        self.dataset_dir = Path(dataset_dir)

    def load_json(self, filename: str = "training_data.json") -> List[Dict]:
        """
        Load data from JSON file.
        Expected format: [{"question": "...", "answer": "...", "category": "..."}]
        
        Args:
            filename: Name of JSON file
            
        Returns:
            List of data dictionaries
        """
        filepath = self.dataset_dir / filename
        
        if not filepath.exists():
            logger.warning(f"File not found: {filepath}")
            return []
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        logger.info(f"Loaded {len(data)} records from {filename}")
        return data

    def load_csv(self, filename: str = "training_data.csv") -> List[Dict]:
        """
        Load data from CSV file.
        Expected columns: question, answer, category
        
        Args:
            filename: Name of CSV file
            
        Returns:
            List of data dictionaries
        """
        filepath = self.dataset_dir / filename
        
        if not filepath.exists():
            logger.warning(f"File not found: {filepath}")
            return []
        
        data = []
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append({
                    'question': row.get('question', ''),
                    'answer': row.get('answer', ''),
                    'category': row.get('category', 'general')
                })
        
        logger.info(f"Loaded {len(data)} records from {filename}")
        return data

    def load_text_files(self) -> Tuple[List[str], List[str], List[str]]:
        """
        Load data from separate text files.
        Expected files: questions.txt, answers.txt, categories.txt (optional)
        
        Returns:
            Tuple of (questions, answers, categories)
        """
        questions_file = self.dataset_dir / "questions.txt"
        answers_file = self.dataset_dir / "answers.txt"
        categories_file = self.dataset_dir / "categories.txt"
        
        if not questions_file.exists() or not answers_file.exists():
            logger.warning(f"Required files not found in {self.dataset_dir}")
            return [], [], []
        
        # Load questions
        with open(questions_file, 'r', encoding='utf-8') as f:
            questions = [line.strip() for line in f if line.strip()]
        
        # Load answers
        with open(answers_file, 'r', encoding='utf-8') as f:
            answers = [line.strip() for line in f if line.strip()]
        
        # Load categories (optional)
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
        
        logger.info(f"Loaded {len(questions)} records from text files")
        return questions, answers, categories

    def validate_data(self, data: List[Dict]) -> Tuple[bool, List[str]]:
        """
        Validate loaded data.
        
        Args:
            data: List of data dictionaries
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        if not data:
            errors.append("No data loaded")
            return False, errors
        
        for idx, item in enumerate(data):
            if not isinstance(item, dict):
                errors.append(f"Item {idx} is not a dictionary")
                continue
            
            if 'question' not in item or not item['question']:
                errors.append(f"Item {idx} missing or empty 'question'")
            
            if 'answer' not in item or not item['answer']:
                errors.append(f"Item {idx} missing or empty 'answer'")
            
            if 'category' not in item:
                logger.warning(f"Item {idx} missing 'category', will use 'general'")
                item['category'] = 'general'
        
        is_valid = len(errors) == 0
        return is_valid, errors

    def create_sample_data(self) -> None:
        """
        Create sample training data file for reference.
        This creates an example JSON file in the dataset directory.
        """
        self.dataset_dir.mkdir(exist_ok=True)
        
        sample_data = [
            {
                "question": "What is Section 302 IPC?",
                "answer": "Section 302 of the Indian Penal Code (IPC) deals with punishment for murder. Whoever commits murder shall be punished with death or imprisonment for life, and shall also be liable to fine.",
                "category": "criminal_law"
            },
            {
                "question": "What are the rights under Article 21?",
                "answer": "Article 21 of the Constitution of India provides that no person shall be deprived of his life or personal liberty except according to procedure established by law. This is a fundamental right.",
                "category": "constitutional_law"
            },
            {
                "question": "What is defamation under IPC?",
                "answer": "Defamation under IPC is covered under Sections 499 and 500. Whoever makes or publishes any imputation concerning any person intending to harm the reputation of such person is said to defame that person.",
                "category": "criminal_law"
            },
            {
                "question": "What is theft according to IPC?",
                "answer": "Theft is defined under Section 378 of IPC. Whoever intending to take dishonestly any movable property out of the possession of any person without that person's consent, commits theft.",
                "category": "criminal_law"
            },
            {
                "question": "What is the right to equality?",
                "answer": "Right to Equality is enshrined in Articles 14-18 of the Constitution. Article 14 provides equality before law. Article 15 prohibits discrimination on grounds of religion, race, caste, sex or place of birth.",
                "category": "constitutional_law"
            }
        ]
        
        sample_file = self.dataset_dir / "sample_training_data.json"
        
        with open(sample_file, 'w', encoding='utf-8') as f:
            json.dump(sample_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✓ Created sample data at {sample_file}")
        print(f"\n✓ Sample training data created at: {sample_file}")
        print("You can use this as a reference to create your own training_data.json file.")

    def export_to_json(self, questions: List[str], answers: List[str], 
                      categories: List[str], filename: str = "training_data.json") -> None:
        """
        Export data to JSON format.
        
        Args:
            questions: List of questions
            answers: List of answers
            categories: List of categories
            filename: Output filename
        """
        self.dataset_dir.mkdir(exist_ok=True)
        
        data = [
            {
                "question": q,
                "answer": a,
                "category": c
            }
            for q, a, c in zip(questions, answers, categories)
        ]
        
        filepath = self.dataset_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✓ Exported {len(data)} records to {filepath}")
